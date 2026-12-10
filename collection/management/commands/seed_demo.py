from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.crypto import get_random_string

from collection.catalog import DEMO_GAMES, find_game
from collection.catalog_records import save_catalog_game
from collection.models import CollectionEntry, WishlistEntry


class Command(BaseCommand):
    help = "Create local demo accounts and populate a sample collection and wishlist."

    def handle(self, *args, **options):
        if not settings.IGDB_DEMO:
            raise CommandError(
                "Run seed_demo in offline demo mode with IGDB credentials unset."
            )

        accounts = []
        with transaction.atomic():
            collector, password = self._account("demo_collector")
            accounts.append((collector.username, password))
            if password:
                games = [save_catalog_game(find_game(row["id"])) for row in DEMO_GAMES]
                for position, game in enumerate(games[:-1]):
                    status = CollectionEntry.Status.values[
                        position % len(CollectionEntry.Status)
                    ]
                    sample_rating = position == 1
                    entry = CollectionEntry.objects.create(
                        owner=collector,
                        game=game,
                        status=status,
                        rating_steps=15 if sample_rating else None,
                        rated_status=status if sample_rating else "",
                        review="A memorable setting and a great soundtrack."
                        if sample_rating
                        else "",
                    )
                    platform = game.platforms.order_by("name", "pk").first()
                    if platform:
                        entry.selected_platforms.add(platform)
                WishlistEntry.objects.create(owner=collector, game=games[-1])
            visitor, password = self._account("demo_visitor")
            accounts.append((visitor.username, password))

        for username, password in accounts:
            if password:
                self.stdout.write(f"{username} / {password}")
            else:
                self.stdout.write(
                    f"{username} already exists. Its password and data were preserved."
                )

    def _account(self, username):
        user, created = get_user_model().objects.get_or_create(username=username)
        if not created:
            return user, None
        password = get_random_string(24)
        user.set_password(password)
        user.save(update_fields=["password"])
        return user, password
