from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models import Value
from django.test import TestCase, override_settings
from django.urls import reverse

from . import catalog
from .models import CollectionEntry, Game, Genre, Platform, WishlistEntry


class LibraryTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user("owner")
        self.client.force_login(self.owner)
        self.entry = CollectionEntry.objects.create(
            owner=self.owner,
            game=Game.objects.create(igdb_id=71, title="Below the Tide"),
            status=CollectionEntry.Status.PLAYING,
            rating_steps=15,
            rated_status=CollectionEntry.Status.PLAYING,
        )

    def test_editing_only_status_preserves_rating_snapshot(self):
        self.client.post(
            reverse("collection:edit", args=[self.entry.pk]),
            {"status": "completed", "rating": "7.5", "review": ""},
        )
        self.entry.refresh_from_db()
        self.assertEqual(self.entry.status, CollectionEntry.Status.COMPLETED)
        self.assertEqual(self.entry.rated_status, CollectionEntry.Status.PLAYING)
        self.assertEqual(self.entry.rating_steps, 15)

    def test_score_change_captures_resulting_status_and_can_clear_with_review(self):
        url = reverse("collection:edit", args=[self.entry.pk])
        self.assertRedirects(
            self.client.post(
                url, {"status": "completed", "rating": "9", "review": "Enjoyed it"}
            ),
            reverse("collection:detail", args=[self.entry.pk]),
        )
        self.entry.refresh_from_db()
        self.assertEqual(
            (self.entry.rating_steps, self.entry.rated_status), (18, "completed")
        )
        response = self.client.post(
            url, {"status": "completed", "rating": "", "review": "Enjoyed it"}
        )
        self.assertContains(response, "Keep a rating or remove the written review.")
        self.entry.refresh_from_db()
        self.assertEqual(self.entry.review, "Enjoyed it")
        self.assertEqual(self.entry.rating_steps, 18)
        self.client.post(url, {"status": "completed", "rating": "", "review": "  "})
        self.entry.refresh_from_db()
        self.assertEqual(
            (self.entry.rating_steps, self.entry.rated_status, self.entry.review),
            (None, "", ""),
        )

    def test_rating_boundaries_and_half_point_steps(self):
        url = reverse("collection:edit", args=[self.entry.pk])
        for score in ("0.5", "7.25", "10.5"):
            with self.subTest(score=score):
                response = self.client.post(url, {"status": "playing", "rating": score})
                self.assertTrue(response.context["form"].has_error("rating"))
        for score in ("1", "7.5", "10"):
            with self.subTest(score=score):
                response = self.client.post(url, {"status": "playing", "rating": score})
                self.assertEqual(response.status_code, 302)

    def test_database_rejects_out_of_range_or_fractional_steps_and_review_without_score(
        self,
    ):
        entry = CollectionEntry.objects.filter(pk=self.entry.pk)
        for score in (1, 2.5, 21):
            with (
                self.subTest(score=score),
                self.assertRaises(IntegrityError),
                transaction.atomic(),
            ):
                entry.update(rating_steps=Value(score))
        with self.assertRaises(IntegrityError), transaction.atomic():
            entry.update(rating_steps=None, rated_status="", review="A review")

    def test_database_rejects_duplicate_collection_and_wishlist_entries(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            CollectionEntry.objects.create(owner=self.owner, game=self.entry.game)
        wishlist_game = Game.objects.create(igdb_id=72, title="Wishlist Game")
        WishlistEntry.objects.create(owner=self.owner, game=wishlist_game)
        with self.assertRaises(IntegrityError), transaction.atomic():
            WishlistEntry.objects.create(owner=self.owner, game=wishlist_game)

        other = get_user_model().objects.create_user("another-owner")
        CollectionEntry.objects.create(owner=other, game=self.entry.game)
        WishlistEntry.objects.create(owner=other, game=wishlist_game)

    def test_expired_htmx_session_redirects_to_login_without_serving_private_data(self):
        self.client.logout()
        headers = {"HX-Request": "true"}
        search = reverse("collection:search")
        response = self.client.get(
            search, {"q": self.entry.game.title}, headers=headers
        )
        target = urlsplit(response.headers["HX-Redirect"])
        self.assertEqual(target.path, reverse("login"))
        self.assertTrue(parse_qs(target.query)["next"][0].startswith(f"{search}?q="))
        self.assertEqual(response.content, b"")
        self.assertIn("no-store", response.headers["Cache-Control"])

        status = reverse("collection:status", args=[self.entry.pk])
        response = self.client.post(status, {"status": "completed"}, headers=headers)
        target = urlsplit(response.headers["HX-Redirect"])
        self.assertEqual(parse_qs(target.query)["next"], [reverse("collection:index")])
        self.entry.refresh_from_db()
        self.assertEqual(self.entry.status, CollectionEntry.Status.PLAYING)

    def test_historical_platform_can_be_kept_or_removed_but_not_added_again(self):
        platform = Platform.objects.create(igdb_id=101, name="Switch")
        self.entry.selected_platforms.add(platform)
        url = reverse("collection:edit", args=[self.entry.pk])
        data = {"status": "playing", "rating": "7.5", "platforms": [platform.pk]}
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertTrue(self.entry.selected_platforms.filter(pk=platform.pk).exists())
        self.client.post(url, {"status": "playing", "rating": "7.5"})
        response = self.client.post(url, data)
        self.assertTrue(response.context["form"].has_error("platforms"))

    def test_review_and_mutations_are_private(self):
        self.client.force_login(get_user_model().objects.create_user("second"))
        for action in ("detail", "edit", "delete"):
            with self.subTest(action=action):
                url = reverse(f"collection:{action}", args=[self.entry.pk])
                self.assertEqual(self.client.get(url).status_code, 404)
                if action != "detail":
                    self.assertEqual(self.client.post(url).status_code, 404)
        self.assertEqual(
            self.client.post(
                reverse("collection:status", args=[self.entry.pk]),
                {"status": "completed"},
                headers={"HX-Request": "true"},
            ).status_code,
            404,
        )

    def test_delete_confirms_and_re_add_starts_fresh(self):
        self.entry.game.igdb_id = 900001
        self.entry.game.save(update_fields=["igdb_id"])
        other = get_user_model().objects.create_user("other")
        other_entry = CollectionEntry.objects.create(owner=other, game=self.entry.game)
        url = reverse("collection:delete", args=[self.entry.pk])
        self.assertContains(
            self.client.get(url), "This deletes your platform selections"
        )
        self.assertTrue(CollectionEntry.objects.filter(pk=self.entry.pk).exists())
        self.assertRedirects(self.client.post(url), reverse("collection:index"))
        self.assertTrue(CollectionEntry.objects.filter(pk=other_entry.pk).exists())
        with self.settings(IGDB_DEMO=True):
            self.client.post(reverse("collection:add", args=[900001]))
        fresh = CollectionEntry.objects.get(owner=self.owner)
        self.assertNotEqual(fresh.pk, self.entry.pk)
        self.assertEqual(
            (fresh.status, fresh.rating_steps, fresh.review), ("not_started", None, "")
        )

    def test_browse_combines_filters_and_sorts_ties_across_pages(self):
        adventure = Genre.objects.create(igdb_id=1, name="Adventure")
        pc = Platform.objects.create(igdb_id=1, name="PC")
        matches = []
        for number in range(7):
            game = Game.objects.create(igdb_id=200 + number, title="Same title")
            game.genres.add(adventure)
            entry = CollectionEntry.objects.create(
                owner=self.owner, game=game, status="playing"
            )
            entry.selected_platforms.add(pc)
            matches.append(entry.pk)
        self.entry.game.genres.add(adventure)
        self.entry.game.platforms.add(pc)
        self.entry.game.title = "Same title"
        self.entry.game.save(update_fields=["title"])
        url = reverse("collection:index")
        filters = {
            "q": "same",
            "genre": adventure.pk,
            "platform": pc.pk,
            "status": "playing",
            "sort": "title",
        }
        response = self.client.get(url, filters)
        self.assertEqual([entry.pk for entry in response.context["page"]], matches[:6])
        self.assertIn("status=playing", response.context["next_query"])
        self.assertIn("q=same", response.context["next_query"])
        response = self.client.get(
            url, {**filters, "page": 2}, headers={"HX-Request": "true"}
        )
        self.assertTemplateUsed(response, "collection/results.html")
        self.assertNotContains(response, "<!doctype html>")
        self.assertIn("HX-Request", response.headers["Vary"])
        self.assertEqual([entry.pk for entry in response.context["page"]], matches[6:])

    def test_status_fragment_updates_filter_results_without_altering_rating_context(
        self,
    ):
        url = reverse("collection:status", args=[self.entry.pk]) + "?status=playing"
        fragment = {"HX-Request": "true"}
        self.assertContains(
            self.client.post(url, {"status": "invalid"}, headers=fragment),
            "Choose a valid play status.",
            status_code=422,
        )
        response = self.client.post(url, {"status": "completed"}, headers=fragment)
        self.assertContains(response, "No games match")
        self.assertNotContains(response, "<!doctype html>")
        self.entry.refresh_from_db()
        self.assertEqual(
            (self.entry.status, self.entry.rated_status), ("completed", "playing")
        )
        self.assertRedirects(
            self.client.post(url, {"status": "playing"}), "/?status=playing"
        )

    @override_settings(IGDB_DEMO=True)
    def test_catalog_fragments_show_errors_and_restore_full_page_on_history(self):
        url = reverse("collection:search")
        fragment = {"HX-Request": "true"}
        response = self.client.get(url, {"q": "Tide"}, headers=fragment)
        self.assertContains(response, "Below the Tide")
        self.assertNotContains(response, "<!doctype html>")
        self.assertContains(
            self.client.get(
                url,
                {"q": "Tide"},
                headers={**fragment, "HX-History-Restore-Request": "true"},
            ),
            "<!doctype html>",
        )
        with patch(
            "collection.catalog.search_games", side_effect=catalog.CatalogUnavailable
        ):
            response = self.client.get(url, {"q": "Tide"}, headers=fragment)
        self.assertContains(response, "temporarily unavailable", status_code=503)
        self.assertNotContains(response, "<!doctype html>", status_code=503)
