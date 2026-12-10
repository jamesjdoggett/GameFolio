from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import (
    require_http_methods,
    require_POST,
    require_safe,
)

from . import catalog
from .forms import AddGameForm, CatalogSearchForm
from .models import CollectionEntry, Game, Genre, Platform


@never_cache
@require_http_methods(["GET", "POST"])
def signup(request):
    if request.user.is_authenticated:
        return redirect("collection:index")
    form = UserCreationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        return redirect("collection:index")
    return render(request, "registration/signup.html", {"form": form})


@never_cache
@login_required
@require_safe
def index(request):
    entries = (
        CollectionEntry.objects.filter(owner=request.user)
        .select_related("game")
        .prefetch_related("game__genres", "selected_platforms")
        .order_by("-added_at", "-pk")
    )
    return render(request, "collection/index.html", {"entries": entries})


@never_cache
@login_required
@require_safe
def search(request):
    form = CatalogSearchForm(request.GET if "q" in request.GET else None)
    context = {"form": form, "statuses": CollectionEntry.Status.choices}
    status = 200
    if form.is_bound and form.is_valid():
        try:
            context["games"] = catalog.search_games(form.cleaned_data["q"])
            context["searched"] = True
        except catalog.CatalogUnavailable:
            context["unavailable"] = True
            status = 503
    return render(request, "collection/search.html", context, status=status)


@never_cache
@login_required
@require_POST
def add(request, igdb_id):
    saved_game = Game.objects.filter(igdb_id=igdb_id).first()
    if CollectionEntry.objects.filter(owner=request.user, game=saved_game).exists():
        messages.info(request, "That game is already in your collection.")
        return redirect("collection:index")

    try:
        record = catalog.find_game(igdb_id)
    except catalog.CatalogUnavailable:
        if saved_game is None:
            return render(
                request,
                "collection/search.html",
                {"form": CatalogSearchForm(), "unavailable": True},
                status=503,
            )
        record = None
        platforms = [
            {"id": platform.igdb_id, "name": platform.name}
            for platform in saved_game.platforms.all()
        ]
    else:
        if record is None or record["id"] != igdb_id:
            raise Http404("Game not found.")
        platforms = record["platforms"]

    form = AddGameForm(request.POST, platforms=platforms)
    if not form.is_valid():
        return render(request, "collection/add_error.html", {"form": form}, status=400)

    with transaction.atomic():
        game = saved_game if record is None else _save_catalog_game(record)
        entry, created = CollectionEntry.objects.get_or_create(
            owner=request.user,
            game=game,
            defaults={
                "status": form.cleaned_data["status"]
                or CollectionEntry.Status.NOT_STARTED
            },
        )
        if created:
            entry.selected_platforms.set(
                game.platforms.filter(igdb_id__in=form.cleaned_data["platforms"])
            )

    messages.info(
        request,
        "Game added to your collection." if created else "That game is already saved.",
    )
    return redirect("collection:index")


def _save_catalog_game(record):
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
