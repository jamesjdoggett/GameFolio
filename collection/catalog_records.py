from .models import Game, Genre, Platform


def save_catalog_game(record):
    """Persist verified catalog metadata within the caller's transaction."""
    game, _ = Game.objects.update_or_create(
        igdb_id=record["id"],
        defaults={
            "title": record["title"],
            "release_year": record["release_year"],
            "cover_id": record["cover_id"],
        },
    )
    for relation, model, items in (
        (game.platforms, Platform, record["platforms"]),
        (game.genres, Genre, record["genres"]),
    ):
        related = [
            model.objects.update_or_create(
                igdb_id=item["id"], defaults={"name": item["name"]}
            )[0]
            for item in items
        ]
        relation.set(related)
    return game
