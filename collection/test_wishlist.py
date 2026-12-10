from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.db.models import QuerySet
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from . import catalog
from .models import CollectionEntry, Game, WishlistEntry

FRAGMENT = {"HX-Request": "true"}


class WishlistTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user("wishlist-owner")
        self.other = get_user_model().objects.create_user("other-collector")
        self.game = Game.objects.create(igdb_id=900001, title="Below the Tide")
        self.client.force_login(self.owner)

    def test_move_transfers_only_the_owners_wishlist_entry(self):
        wanted = WishlistEntry.objects.create(owner=self.owner, game=self.game)
        other_wanted = WishlistEntry.objects.create(owner=self.other, game=self.game)

        self.client.post(reverse("collection:wishlist_move", args=[wanted.pk]))

        entries = CollectionEntry.objects.filter(owner=self.owner, game=self.game)
        self.assertEqual(entries.count(), 1)
        self.assertEqual(entries.get().status, CollectionEntry.Status.NOT_STARTED)
        self.assertFalse(WishlistEntry.objects.filter(pk=wanted.pk).exists())
        self.assertTrue(WishlistEntry.objects.filter(pk=other_wanted.pk).exists())

    def test_move_rolls_back_collection_creation_when_wishlist_cleanup_fails(self):
        wanted = WishlistEntry.objects.create(owner=self.owner, game=self.game)
        url = reverse("collection:wishlist_move", args=[wanted.pk])

        def fail_cleanup():
            self.assertTrue(
                CollectionEntry.objects.filter(
                    owner=self.owner, game=self.game
                ).exists()
            )
            raise IntegrityError("Simulated wishlist cleanup failure")

        with patch.object(QuerySet, "delete", side_effect=fail_cleanup):
            response = self.client.post(url, headers=FRAGMENT)

        self.assertContains(response, "The game could not be moved.", status_code=422)
        self.assertContains(response, "1 game", status_code=422)
        self.assertTrue(WishlistEntry.objects.filter(pk=wanted.pk).exists())
        self.assertFalse(
            CollectionEntry.objects.filter(owner=self.owner, game=self.game).exists()
        )

    def test_add_is_idempotent_and_cannot_add_an_owned_game(self):
        url = reverse("collection:wishlist_add", args=[self.game.igdb_id])
        self.assertContains(
            self.client.post(url, headers=FRAGMENT), "Added to your wishlist."
        )
        self.assertContains(
            self.client.post(url, headers=FRAGMENT),
            "That game is already on your wishlist.",
        )
        wishlist = WishlistEntry.objects.filter(owner=self.owner, game=self.game)
        self.assertEqual(wishlist.count(), 1)
        wishlist.delete()
        CollectionEntry.objects.create(owner=self.owner, game=self.game)
        self.assertContains(
            self.client.post(url, headers=FRAGMENT),
            "That game is already in your collection.",
        )
        self.assertFalse(wishlist.exists())

    def test_wishlist_is_private_and_mutations_require_csrf_protected_post(self):
        url = reverse("collection:wishlist")
        other_entry = WishlistEntry.objects.create(owner=self.other, game=self.game)
        self.assertNotContains(self.client.get(url, headers=FRAGMENT), self.game.title)
        for action in ("wishlist_move", "wishlist_remove"):
            forbidden = reverse(f"collection:{action}", args=[other_entry.pk])
            self.assertEqual(
                self.client.post(forbidden, headers=FRAGMENT).status_code, 404
            )
        self.assertTrue(WishlistEntry.objects.filter(pk=other_entry.pk).exists())

        anonymous = Client()
        self.assertRedirects(anonymous.get(url), f"/accounts/login/?next={url}")
        protected_client = Client(enforce_csrf_checks=True)
        protected_client.force_login(self.owner)
        wanted = WishlistEntry.objects.create(owner=self.owner, game=self.game)
        for action, identifier in (
            ("wishlist_add", self.game.igdb_id),
            ("wishlist_move", wanted.pk),
            ("wishlist_remove", wanted.pk),
        ):
            action_url = reverse(f"collection:{action}", args=[identifier])
            self.assertEqual(protected_client.get(action_url).status_code, 405)
            self.assertEqual(
                protected_client.post(action_url, headers=FRAGMENT).status_code, 403
            )

    def test_move_and_remove_update_wishlist_fragment_using_local_data(self):
        wanted = WishlistEntry.objects.create(owner=self.owner, game=self.game)
        another_game = Game.objects.create(igdb_id=99, title="Another game")
        another = WishlistEntry.objects.create(owner=self.owner, game=another_game)
        with patch(
            "collection.catalog.find_game", side_effect=catalog.CatalogUnavailable
        ) as lookup:
            listing = self.client.get(reverse("collection:wishlist"))
            self.assertContains(listing, "2 games")
            self.assertIn("no-store", listing.headers["Cache-Control"])
            moved = self.client.post(
                reverse("collection:wishlist_move", args=[wanted.pk]), headers=FRAGMENT
            )
            removed = self.client.post(
                reverse("collection:wishlist_remove", args=[another.pk]),
                headers=FRAGMENT,
            )
        lookup.assert_not_called()
        self.assertContains(moved, "Moved Below the Tide to your collection.")
        self.assertContains(moved, "1 game")
        self.assertContains(moved, "Another game")
        self.assertNotContains(moved, "<!doctype html>")
        self.assertContains(removed, "0 games")
        self.assertContains(removed, "Your wishlist is empty.")

    @override_settings(IGDB_DEMO=True)
    def test_catalog_add_cleans_up_only_matching_wishlist_and_leaves_it_on_validation_failure(
        self,
    ):
        wanted = WishlistEntry.objects.create(owner=self.owner, game=self.game)
        other_entry = WishlistEntry.objects.create(owner=self.other, game=self.game)
        url = reverse("collection:add", args=[self.game.igdb_id])
        self.assertEqual(self.client.post(url, {"platforms": ["999"]}).status_code, 400)
        self.assertTrue(WishlistEntry.objects.filter(pk=wanted.pk).exists())
        self.assertRedirects(self.client.post(url), reverse("collection:index"))
        self.assertFalse(WishlistEntry.objects.filter(pk=wanted.pk).exists())
        self.assertTrue(WishlistEntry.objects.filter(pk=other_entry.pk).exists())

    @override_settings(IGDB_DEMO=True)
    def test_new_catalog_game_can_be_wishlisted_using_ordinary_forms(self):
        url = reverse("collection:wishlist_add", args=[900002])
        listing = reverse("collection:wishlist")
        self.assertRedirects(self.client.post(url), listing)
        entry = WishlistEntry.objects.get(owner=self.owner, game__igdb_id=900002)
        self.assertRedirects(
            self.client.post(reverse("collection:wishlist_remove", args=[entry.pk])),
            listing,
        )
        self.client.post(url)
        entry = WishlistEntry.objects.get(owner=self.owner, game__igdb_id=900002)
        self.assertRedirects(
            self.client.post(reverse("collection:wishlist_move", args=[entry.pk])),
            listing,
        )
        self.assertTrue(
            CollectionEntry.objects.filter(
                owner=self.owner, game__igdb_id=900002
            ).exists()
        )
        self.assertEqual(
            self.client.post(reverse("collection:wishlist_add", args=[1])).status_code,
            404,
        )

    def test_add_keeps_saved_games_available_and_reports_new_lookup_outage(self):
        with patch(
            "collection.catalog.find_game", side_effect=catalog.CatalogUnavailable
        ):
            response = self.client.post(
                reverse("collection:wishlist_add", args=[self.game.igdb_id]),
                headers=FRAGMENT,
            )
            self.assertContains(response, "Added to your wishlist.")
            response = self.client.post(
                reverse("collection:wishlist_add", args=[900002]), headers=FRAGMENT
            )
            self.assertContains(response, "temporarily unavailable", status_code=503)
            self.assertContains(response, "Add to wishlist", status_code=503)
        self.assertEqual(WishlistEntry.objects.filter(owner=self.owner).count(), 1)
