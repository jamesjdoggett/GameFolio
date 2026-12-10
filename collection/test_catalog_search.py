import os
import subprocess
import sys
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from . import catalog
from .models import CollectionEntry, Game


def row(igdb_id, title):
    return {"id": igdb_id, "name": title}


@override_settings(
    IGDB_DEMO=False, IGDB_CLIENT_ID="fake-client", IGDB_CLIENT_SECRET="fake-secret"
)
class LiveCatalogSearchTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("live-search-review")
        self.client.force_login(self.user)
        self.search_url = reverse("collection:search")
        self.enterContext(patch("collection.catalog.client", catalog.IGDBClient()))
        self.enterContext(patch("collection.catalog.time.sleep"))

    def test_live_search_uses_igdb_and_promotes_exact_and_prefix_matches(self):
        returned = [
            row(93, "A Minecraft Story"),
            row(91, "Minecraft Dungeons"),
            row(92, "Minecraft"),
        ]
        with patch(
            "collection.catalog._post",
            side_effect=[{"access_token": "token", "expires_in": 3600}, returned],
        ) as upstream:
            response = self.client.get(self.search_url, {"q": "  MINECRAFT  "})
        self.assertContains(response, "Live catalog powered by IGDB")
        self.assertEqual(
            [game["id"] for game in response.context["games"]], [92, 91, 93]
        )
        _, search = upstream.call_args_list
        self.assertEqual(search.args[0], "https://api.igdb.com/v4/games")
        self.assertIn('search "MINECRAFT"; limit 25; offset 0;', search.args[1])

    def test_next_page_preserves_search_state_and_distinct_same_title_releases(self):
        first_batch = [row(n, f"God of War variant {n}") for n in range(1, 25)]
        releases = [
            {"id": 201, "name": "God of War", "first_release_date": 1111536000},
            {"id": 202, "name": "God of War", "first_release_date": 1524182400},
        ]
        with patch(
            "collection.catalog._post",
            side_effect=[
                {"access_token": "token", "expires_in": 3600},
                [*first_batch, releases[0]],
                releases,
                [releases[1]],
            ],
        ) as upstream:
            first = self.client.get(self.search_url, {"q": "God of War"})
            self.assertEqual(len(first.context["games"]), 24)
            next_url = first.context["next_search_url"]
            self.assertContains(first, "Next results")
            second = self.client.get(next_url, headers={"HX-Request": "true"})
            self.assertIn("offset 24;", upstream.call_args.args[1])
            add_url = reverse("collection:add", args=[202])
            self.assertRedirects(self.client.post(add_url), reverse("collection:index"))
            self.assertRedirects(self.client.post(add_url), reverse("collection:index"))
        self.assertIn("q=God+of+War", next_url)
        self.assertIn("page=2", next_url)
        self.assertIn("where id = 202;", upstream.call_args.args[1])
        self.assertEqual(
            CollectionEntry.objects.filter(owner=self.user, game__igdb_id=202).count(),
            1,
        )
        self.assertContains(second, "2005")
        self.assertContains(second, "2018")
        self.assertContains(second, "Previous results")
        self.assertNotContains(second, "Next results")
        self.assertNotContains(second, "<!doctype html>")
        self.assertEqual([game["id"] for game in second.context["games"]], [201, 202])

    def test_empty_similarity_search_falls_back_to_title_contains(self):
        rows = [row(n, f"Some Game {n}") for n in range(1, 26)]
        with patch(
            "collection.catalog._post",
            side_effect=[
                {"access_token": "token", "expires_in": 3600},
                [],
                rows,
                [rows[-1]],
            ],
        ) as upstream:
            first = self.client.get(self.search_url, {"q": "Some Game"})
            next_url = first.context["next_search_url"]
            second = self.client.get(next_url)
        self.assertIn("match=contains", next_url)
        self.assertIn('where name ~ *"Some Game"*;', upstream.call_args_list[2].args[1])
        self.assertIn('where name ~ *"Some Game"*;', upstream.call_args.args[1])
        self.assertIn("offset 24;", upstream.call_args.args[1])
        self.assertEqual([game["id"] for game in second.context["games"]], [25])

    def test_one_incomplete_row_does_not_hide_other_matches_and_blank_metadata_is_allowed(
        self,
    ):
        games = [
            {"id": 83},
            {**row(84, "Valid Game"), "genres": None, "platforms": None},
            row(84, "Repeated provider row"),
        ]
        with patch(
            "collection.catalog._post",
            side_effect=[{"access_token": "token", "expires_in": 3600}, games],
        ):
            response = self.client.get(self.search_url, {"q": "Valid Game"})
        self.assertEqual(
            [game["title"] for game in response.context["games"]], ["Valid Game"]
        )

    def test_outage_does_not_fall_back_to_demo_and_collection_stays_visible(self):
        game = Game.objects.create(igdb_id=27, title="Previously Saved")
        CollectionEntry.objects.create(owner=self.user, game=game)
        with patch("collection.catalog._post", side_effect=OSError):
            response = self.client.get(
                self.search_url, {"q": "Tide"}, headers={"HX-Request": "true"}
            )
        self.assertContains(response, "temporarily unavailable", status_code=503)
        self.assertNotContains(response, "Below the Tide", status_code=503)
        self.assertContains(
            self.client.get(reverse("collection:index")), "Previously Saved"
        )

    @override_settings(IGDB_CLIENT_ID="", IGDB_CLIENT_SECRET="")
    def test_missing_credentials_show_configuration_feedback_instead_of_empty_results(
        self,
    ):
        with patch("collection.catalog._post") as upstream:
            response = self.client.get(self.search_url, {"q": "Minecraft"})
        upstream.assert_not_called()
        self.assertContains(response, "needs to be configured", status_code=503)
        self.assertNotContains(response, "No games matched", status_code=503)

    @override_settings(IGDB_DEMO=True)
    def test_explicit_demo_search_discloses_its_limited_scope(self):
        response = self.client.get(self.search_url, {"q": "Tide"})
        self.assertContains(response, "Fictional sample games")
        self.assertContains(response, "Below the Tide")

    def test_credentials_override_demo_flag_at_startup(self):
        subprocess.run(
            [
                sys.executable,
                "-c",
                "from gamefolio.settings import IGDB_DEMO; assert not IGDB_DEMO",
            ],
            cwd=settings.BASE_DIR,
            env={
                **os.environ,
                "DJANGO_DEBUG": "1",
                "GAMEFOLIO_DEMO": "1",
                "IGDB_CLIENT_ID": "fake-client",
                "IGDB_CLIENT_SECRET": "fake-secret",
            },
            check=True,
        )
