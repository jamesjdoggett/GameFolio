from decimal import Decimal
from uuid import uuid4

from django.conf import settings
from django.db import models


class Genre(models.Model):
    igdb_id = models.PositiveBigIntegerField(unique=True)
    name = models.CharField(max_length=200)

    def __str__(self):
        return self.name


class Platform(models.Model):
    igdb_id = models.PositiveBigIntegerField(unique=True)
    name = models.CharField(max_length=200)

    def __str__(self):
        return self.name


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
    rating_steps = models.PositiveSmallIntegerField(null=True, blank=True)
    rated_status = models.CharField(max_length=16, choices=Status.choices, blank=True)
    review = models.TextField(blank=True)
    custom_cover = models.FileField(upload_to="covers/", blank=True)
    added_at = models.DateTimeField(auto_now_add=True)

    @property
    def rating(self):
        return Decimal(self.rating_steps) / 2 if self.rating_steps is not None else None

    class Meta:
        constraints = (
            models.UniqueConstraint(
                fields=["owner", "game"], name="unique_collection_owner_game"
            ),
            models.CheckConstraint(
                condition=models.Q(rating_steps__isnull=True)
                | models.Q(rating_steps__in=range(2, 21)),
                name="collection_allowed_rating_steps",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    rating_steps__isnull=True, rated_status="", review=""
                )
                | models.Q(
                    rating_steps__isnull=False,
                    rated_status__in=(
                        "not_started",
                        "playing",
                        "on_hold",
                        "completed",
                        "dropped",
                    ),
                ),
                name="collection_rating_context",
            ),
        )


class WishlistEntry(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    game = models.ForeignKey(Game, on_delete=models.PROTECT)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = (
            models.UniqueConstraint(
                fields=["owner", "game"], name="unique_wishlist_owner_game"
            ),
        )


class CollectionShare(models.Model):
    owner = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    token = models.CharField(max_length=43, unique=True)


class RecoveryEmail(models.Model):
    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recovery_email",
    )
    verified_address = models.EmailField(null=True, unique=True, blank=True)
    pending_address = models.EmailField(blank=True)
    challenge = models.UUIDField(default=uuid4)
