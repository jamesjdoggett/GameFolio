from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from .models import CollectionEntry, WishlistEntry


class DemoSeedTests(TestCase):
    @override_settings(IGDB_DEMO=True)
    def test_demo_seed_creates_two_accounts_and_preserves_them_on_repeat(self):
        output = StringIO()
        call_command("seed_demo", stdout=output)
        credentials = dict(
            line.split(" / ", 1) for line in output.getvalue().splitlines()
        )
        self.assertTrue(
            self.client.login(
                username="demo_collector", password=credentials["demo_collector"]
            )
        )
        collector = get_user_model().objects.get(username="demo_collector")
        self.assertEqual(CollectionEntry.objects.filter(owner=collector).count(), 7)
        self.assertTrue(
            CollectionEntry.objects.filter(owner=collector, rating_steps=15).exists()
        )
        self.assertEqual(WishlistEntry.objects.filter(owner=collector).count(), 1)
        visitor = get_user_model().objects.get(username="demo_visitor")
        self.assertFalse(CollectionEntry.objects.filter(owner=visitor).exists())
        self.assertFalse(WishlistEntry.objects.filter(owner=visitor).exists())

        call_command("seed_demo", stdout=StringIO())
        self.assertTrue(
            self.client.login(
                username="demo_visitor", password=credentials["demo_visitor"]
            )
        )
        self.assertEqual(CollectionEntry.objects.count(), 7)
        self.assertEqual(WishlistEntry.objects.count(), 1)

    @override_settings(IGDB_DEMO=False)
    def test_seed_refuses_non_demo_mode(self):
        with self.assertRaises(CommandError):
            call_command("seed_demo", stdout=StringIO())
        self.assertFalse(get_user_model().objects.exists())
