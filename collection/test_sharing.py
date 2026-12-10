from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import (
    CollectionEntry,
    CollectionShare,
    Game,
    Genre,
    Platform,
    WishlistEntry,
)


class SharingTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user("share-owner")
        self.client.force_login(self.owner)
        self.visitor = Client()

    def test_disabling_sharing_revokes_the_old_link_for_anonymous_visitors(self):
        share = CollectionShare.objects.create(owner=self.owner, token="existing-link")
        url = reverse("collection:shared", args=[share.token])
        self.assertEqual(self.visitor.get(url).status_code, 200)

        self.client.post(reverse("collection:sharing_disable"))

        self.assertEqual(self.visitor.get(url).status_code, 404)

    def test_sharing_is_opt_in_and_reenable_issues_a_fresh_link(self):
        settings = reverse("collection:sharing")
        enable = reverse("collection:sharing_enable")
        disable = reverse("collection:sharing_disable")
        self.assertContains(self.client.get(settings), "Your collection is private.")
        self.assertFalse(CollectionShare.objects.exists())
        self.assertEqual(self.client.get(enable).status_code, 405)
        self.assertRedirects(self.client.post(enable), settings)
        first = CollectionShare.objects.get(owner=self.owner)
        self.assertRedirects(self.client.post(enable), settings)
        self.assertEqual(
            CollectionShare.objects.get(owner=self.owner).token, first.token
        )
        self.client.post(disable)
        self.client.post(enable)
        new = CollectionShare.objects.get(owner=self.owner)
        self.assertNotEqual(new.token, first.token)
        self.assertEqual(
            self.visitor.get(
                reverse("collection:shared", args=[first.token])
            ).status_code,
            404,
        )
        self.assertEqual(
            self.visitor.get(
                reverse("collection:shared", args=[new.token])
            ).status_code,
            200,
        )

    def test_public_page_shows_only_titles_and_selected_platforms_from_local_data(self):
        game = Game.objects.create(
            igdb_id=1,
            title="Visible Game",
            release_year=1999,
            cover_id="hidden-catalog-cover",
        )
        selected = Platform.objects.create(igdb_id=1, name="Visible Platform")
        available = Platform.objects.create(igdb_id=2, name="Unselected Platform")
        game.platforms.add(selected, available)
        game.genres.add(Genre.objects.create(igdb_id=1, name="Private Genre"))
        entry = CollectionEntry.objects.create(
            owner=self.owner,
            game=game,
            status="playing",
            rating_steps=19,
            rated_status="on_hold",
            review="Private Review",
            custom_cover="covers/private.webp",
        )
        entry.selected_platforms.add(selected)
        WishlistEntry.objects.create(
            owner=self.owner,
            game=Game.objects.create(igdb_id=2, title="Private Wishlist Game"),
        )
        other = get_user_model().objects.create_user("other")
        CollectionEntry.objects.create(
            owner=other, game=Game.objects.create(igdb_id=3, title="Other Owner Game")
        )
        self.client.post(reverse("collection:sharing_enable"))
        share = CollectionShare.objects.get(owner=self.owner)
        url = reverse("collection:shared", args=[share.token])
        with patch(
            "collection.catalog.find_game",
            side_effect=AssertionError("Live catalog access"),
        ):
            response = self.visitor.get(url)
        self.assertContains(response, "Visible Game")
        self.assertContains(response, "Visible Platform")
        for private_value in (
            "Unselected Platform",
            "Playing",
            "On Hold",
            "9.5/10",
            "Private Review",
            "Private Wishlist Game",
            "Private Genre",
            "share-owner",
            "1999",
            "hidden-catalog-cover",
            reverse("collection:cover_image", args=[entry.pk]),
            "Other Owner Game",
        ):
            self.assertNotContains(response, private_value)
        self.assertIn("no-store", response.headers["Cache-Control"])
        self.assertEqual(response.headers["Referrer-Policy"], "no-referrer")
        self.assertEqual(self.visitor.post(url).status_code, 405)
        self.assertEqual(
            self.visitor.get(
                reverse("collection:cover_image", args=[entry.pk])
            ).status_code,
            302,
        )

    def test_sharing_controls_require_login_and_csrf(self):
        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.owner)
        for action in ("sharing_enable", "sharing_disable"):
            url = reverse(f"collection:{action}")
            self.assertEqual(protected.post(url).status_code, 403)
            self.assertEqual(self.visitor.post(url).status_code, 302)
