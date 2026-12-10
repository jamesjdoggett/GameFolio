from django.conf import settings
from django.db import models


class Genre(models.Model):
    igdb_id = models.PositiveBigIntegerField(unique=True)
    name = models.CharField(max_length=200)


class Platform(models.Model):
    igdb_id = models.PositiveBigIntegerField(unique=True)
    name = models.CharField(max_length=200)


class Game(models.Model):
    igdb_id = models.PositiveBigIntegerField(unique=True)
    title = models.CharField(max_length=300)
    release_year = models.PositiveSmallIntegerField(null=True, blank=True)
    cover_id = models.CharField(max_length=100, blank=True)
    genres = models.ManyToManyField(Genre, blank=True)
    platforms = models.ManyToManyField(Platform, blank=True)


class CollectionEntry(models.Model):
    class Status(models.TextChoices):
        NOT_STARTED = "not_started", "Not Started"
        PLAYING = "playing", "Playing"
        ON_HOLD = "on_hold", "On Hold"
        COMPLETED = "completed", "Completed"
        DROPPED = "dropped", "Dropped"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    game = models.ForeignKey(Game, on_delete=models.PROTECT)
    selected_platforms = models.ManyToManyField(Platform, blank=True)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.NOT_STARTED
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = (
            models.UniqueConstraint(
                fields=["owner", "game"], name="unique_collection_owner_game"
            ),
        )
