from unittest.mock import patch
from urllib.error import HTTPError

from django.contrib.auth import get_user_model
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from . import catalog
from .models import CollectionEntry


@override_settings(IGDB_DEMO=True)
class CollectionTests(TestCase):
    def test_repeated_add_preserves_the_original_platform(self):
        user = get_user_model().objects.create_user("collector")
        self.client.force_login(user)
        url = reverse("collection:add", args=[900001])
        self.client.post(url, {"platforms": ["1"]})
        self.client.post(url, {"platforms": ["2"]})

        entries = CollectionEntry.objects.filter(owner=user, game__igdb_id=900001)
        self.assertEqual(entries.count(), 1)
        self.assertEqual(
            list(entries.get().selected_platforms.values_list("igdb_id", flat=True)),
            [1],
        )

    def test_collection_and_catalog_require_login(self):
        for name in ("index", "search"):
            url = reverse(f"collection:{name}")
            self.assertRedirects(self.client.get(url), f"/accounts/login/?next={url}")
        self.assertEqual(
            self.client.post(reverse("collection:add", args=[900001])).status_code, 302
        )
        self.assertFalse(CollectionEntry.objects.exists())

    def test_registration_login_and_post_logout_without_email(self):
        credentials = {"username": "collector", "password": "phase1!testpassword"}
        response = self.client.post(
            reverse("signup"),
            {
                "username": credentials["username"],
                "password1": credentials["password"],
                "password2": credentials["password"],
            },
        )
        self.assertRedirects(response, reverse("collection:index"))
        self.assertEqual(get_user_model().objects.get(username="collector").email, "")
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.assertRedirects(self.client.post(reverse("logout")), reverse("login"))
        self.assertRedirects(
            self.client.post(reverse("login"), credentials), reverse("collection:index")
        )

    def test_card_uses_local_data_and_is_private(self):
        owner = get_user_model().objects.create_user("owner")
        other = get_user_model().objects.create_user("other")
        self.client.force_login(owner)
        add = reverse("collection:add", args=[900001])
        self.client.post(add, {"platforms": ["1"], "status": "playing"})
        with patch(
            "collection.catalog.find_game", side_effect=catalog.CatalogUnavailable
        ):
            page = self.client.get(reverse("collection:index"))
            self.assertContains(page, "Below the Tide")
            self.assertContains(page, "Playing")
            self.assertContains(page, "PC")
            self.assertContains(page, "Adventure")
            self.assertIn("no-store", page.headers["Cache-Control"])
            self.client.force_login(other)
            self.assertNotContains(
                self.client.get(reverse("collection:index")), "Below the Tide"
            )
            self.assertRedirects(self.client.post(add), reverse("collection:index"))
        self.assertEqual(CollectionEntry.objects.count(), 2)
        self.assertEqual(CollectionEntry.objects.get(owner=other).status, "not_started")

    def test_only_verified_games_and_platforms_can_be_saved(self):
        self.client.force_login(get_user_model().objects.create_user("collector"))
        add = reverse("collection:add", args=[900001])
        self.assertEqual(self.client.get(add).status_code, 405)
        self.assertEqual(self.client.post(add, {"platforms": ["3"]}).status_code, 400)
        self.assertEqual(self.client.post(add, {"status": "invalid"}).status_code, 400)
        self.assertEqual(
            self.client.post(reverse("collection:add", args=[123456])).status_code, 404
        )
        self.assertFalse(CollectionEntry.objects.exists())

    def test_search_distinguishes_blank_empty_and_unavailable_results(self):
        self.client.force_login(get_user_model().objects.create_user("collector"))
        url = reverse("collection:search")
        self.assertNotContains(self.client.get(url), "No games matched")
        self.assertContains(self.client.get(url, {"q": "tide"}), "2024")
        self.assertContains(
            self.client.get(url, {"q": "anything else"}), "No games matched"
        )
        with patch(
            "collection.catalog.search_games", side_effect=catalog.CatalogUnavailable
        ):
            self.assertContains(
                self.client.get(url, {"q": "tide"}),
                "temporarily unavailable",
                status_code=503,
            )

    def test_catalog_refresh_updates_metadata_without_changing_personal_platforms(self):
        first = get_user_model().objects.create_user("first")
        second = get_user_model().objects.create_user("second")
        add = reverse("collection:add", args=[900001])
        self.client.force_login(first)
        self.client.post(add, {"platforms": ["2"]})
        record = catalog.find_game(900001)
        record["title"] = "Below the Tide: Revised"
        record["platforms"] = [{"id": 1, "name": "PC"}]

        self.client.force_login(second)
        with patch("collection.catalog.find_game", return_value=record):
            self.assertRedirects(self.client.post(add), reverse("collection:index"))
        entry = CollectionEntry.objects.get(owner=first)
        self.assertEqual(entry.game.title, "Below the Tide: Revised")
        self.assertEqual(
            list(entry.selected_platforms.values_list("name", flat=True)), ["Switch"]
        )

    def test_add_requires_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(get_user_model().objects.create_user("collector"))
        self.assertEqual(
            client.post(reverse("collection:add", args=[900001])).status_code, 403
        )


@override_settings(
    IGDB_DEMO=False, IGDB_CLIENT_ID="client", IGDB_CLIENT_SECRET="secret"
)
class CatalogTests(SimpleTestCase):
    def test_uses_client_credentials_and_reuses_token(self):
        client = catalog.IGDBClient()
        with patch(
            "collection.catalog._post",
            side_effect=[{"access_token": "token", "expires_in": 3600}, [], []],
        ) as post:
            self.assertEqual(client.query("limit 1;"), [])
            self.assertEqual(client.query("limit 1;"), [])
        auth, first, second = post.call_args_list
        self.assertIn("grant_type=client_credentials", auth.args[1])
        self.assertEqual(
            first.args[2], {"Client-ID": "client", "Authorization": "Bearer token"}
        )
        self.assertEqual(first, second)

    def test_renews_unauthorized_token_once(self):
        client = catalog.IGDBClient()
        unauthorized = HTTPError(
            "https://example.test", 401, "Unauthorized", None, None
        )
        with patch(
            "collection.catalog._post",
            side_effect=[
                {"access_token": "expired", "expires_in": 3600},
                unauthorized,
                {"access_token": "renewed", "expires_in": 3600},
                [],
            ],
        ) as post:
            self.assertEqual(client.query("limit 1;"), [])
        self.assertEqual(post.call_args.args[2]["Authorization"], "Bearer renewed")

    def test_rate_limit_cooldown_avoids_additional_requests(self):
        client = catalog.IGDBClient()
        limited = HTTPError(
            "https://example.test", 429, "Limited", {"Retry-After": "30"}, None
        )
        with patch(
            "collection.catalog._post",
            side_effect=[{"access_token": "token", "expires_in": 3600}, limited],
        ) as post:
            for _ in range(2):
                with self.assertRaises(catalog.CatalogUnavailable):
                    client.query("limit 1;")
        self.assertEqual(post.call_count, 2)
