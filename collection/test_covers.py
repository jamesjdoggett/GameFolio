from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from django.urls import reverse
from PIL import Image

from .covers import MAX_UPLOAD_BYTES
from .models import CollectionEntry, Game


def sample_image(format="PNG", size=(12, 10)):
    buffer = BytesIO()
    with Image.new("RGB", size, "#468078") as image:
        image.save(buffer, format=format)
    return buffer.getvalue()


class CoverTests(TestCase):
    def setUp(self):
        self.media = self.enterContext(TemporaryDirectory())
        self.enterContext(self.settings(MEDIA_ROOT=self.media))
        user = get_user_model().objects.create_user("cover-owner")
        self.entry = CollectionEntry.objects.create(
            owner=user,
            game=Game.objects.create(
                igdb_id=1, title="Cover Game", cover_id="catalog_art"
            ),
        )
        self.client.force_login(user)
        self.edit_url = reverse("collection:cover_edit", args=[self.entry.pk])
        self.image_url = reverse("collection:cover_image", args=[self.entry.pk])

    def _upload(self, name="cover.png", content=None):
        return self.client.post(
            self.edit_url,
            {
                "cover": SimpleUploadedFile(
                    name, sample_image() if content is None else content
                )
            },
        )

    def test_supported_images_replace_the_cover_and_are_served_as_private_webp(self):
        for file_name, file_format in (
            ("game.jpg", "JPEG"),
            ("game.png", "PNG"),
            ("game.webp", "WEBP"),
        ):
            with self.subTest(file_format=file_format):
                self.entry.refresh_from_db()
                old_name = self.entry.custom_cover.name
                with self.captureOnCommitCallbacks(execute=True):
                    self.assertRedirects(
                        self._upload(file_name, sample_image(file_format)),
                        reverse("collection:detail", args=[self.entry.pk]),
                    )
                self.entry.refresh_from_db()
                self.assertTrue(self.entry.custom_cover.name.endswith(".webp"))
                if old_name:
                    self.assertFalse(self.entry.custom_cover.storage.exists(old_name))

        grid = self.client.get(reverse("collection:index"))
        self.assertContains(grid, self.image_url)
        self.assertNotContains(grid, "catalog_art")
        response = self.client.get(self.image_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["Content-Type"], "image/webp")
        self.assertIn("no-store", response.headers["Cache-Control"])
        with Image.open(BytesIO(b"".join(response.streaming_content))) as image:
            self.assertEqual(image.format, "WEBP")
            self.assertEqual(image.size, (12, 10))

    def test_invalid_uploads_preserve_the_existing_cover(self):
        self._upload()
        self.entry.refresh_from_db()
        original = self.entry.custom_cover.name
        for name, contents, error in (
            ("cover.gif", sample_image("GIF"), "Choose a JPEG, PNG, or WebP file."),
            ("cover.png", b"not an image", "The file could not be decoded"),
            ("cover.png", sample_image("JPEG"), "The file could not be decoded"),
            (
                "cover.png",
                b"X" * (MAX_UPLOAD_BYTES + 1),
                "The cover must be 5 MiB or smaller.",
            ),
            (
                "cover.png",
                sample_image(size=(4097, 1)),
                "The cover must be at most 4096 pixels",
            ),
        ):
            with self.subTest(name=name, error=error):
                self.assertContains(self._upload(name, contents), error)
                self.entry.refresh_from_db()
                self.assertEqual(self.entry.custom_cover.name, original)
                self.assertTrue(self.entry.custom_cover.storage.exists(original))

    def test_removal_and_entry_deletion_clean_up_files(self):
        self._upload()
        self.entry.refresh_from_db()
        storage = self.entry.custom_cover.storage
        original = self.entry.custom_cover.name
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("collection:cover_remove", args=[self.entry.pk]))
        self.assertFalse(storage.exists(original))
        self.assertEqual(self.client.get(self.image_url).status_code, 404)
        self.assertContains(self.client.get(reverse("collection:index")), "catalog_art")
        self._upload()
        self.entry.refresh_from_db()
        original = self.entry.custom_cover.name
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("collection:delete", args=[self.entry.pk]))
        self.assertFalse(storage.exists(original))

    def test_non_owners_cannot_open_change_or_remove_a_cover(self):
        self._upload()
        remove_url = reverse("collection:cover_remove", args=[self.entry.pk])
        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.entry.owner)
        self.assertEqual(protected.post(remove_url).status_code, 403)

        visitor = Client()
        self.assertEqual(visitor.get(self.image_url).status_code, 302)
        visitor.force_login(get_user_model().objects.create_user("not-the-owner"))
        self.assertEqual(visitor.get(self.image_url).status_code, 404)
        self.assertEqual(visitor.get(self.edit_url).status_code, 404)
        self.assertEqual(visitor.post(self.edit_url).status_code, 404)
        self.assertEqual(visitor.post(remove_url).status_code, 404)
