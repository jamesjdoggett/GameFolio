from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import F
from django.db.models.functions import Lower
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import (
    require_http_methods,
    require_POST,
    require_safe,
)
from django.views.decorators.vary import vary_on_headers

from . import catalog
from .forms import (
    AddGameForm,
    CatalogSearchForm,
    CollectionBrowseForm,
    EditEntryForm,
    StatusForm,
)
from .models import CollectionEntry, Game, Genre, Platform

PAGE_SIZE = 6
SORTS = {
    "recent": ("-added_at", "-pk"),
    "title": (Lower("game__title"), "pk"),
    "rating": (F("rating_steps").desc(nulls_last=True), "-added_at", "-pk"),
}


def _is_fragment(request):
    return (
        request.headers.get("HX-Request") == "true"
        and request.headers.get("HX-History-Restore-Request") != "true"
    )


def _owner_entries(request):
    return CollectionEntry.objects.filter(owner=request.user).select_related("game")


def _collection_page(request, *, feedback="", invalid_status=False):
    entries = _owner_entries(request)
    form = CollectionBrowseForm(request.GET or None, entries=entries)
    data = {}
    if form.is_bound:
        form.is_valid()
        data = form.cleaned_data
    if data.get("q"):
        entries = entries.filter(game__title__icontains=data["q"])
    for field, lookup in (
        ("genre", "game__genres"),
        ("platform", "selected_platforms"),
        ("status", "status"),
    ):
        if data.get(field):
            entries = entries.filter(**{lookup: data[field]})
    entries = entries.prefetch_related("game__genres", "selected_platforms").order_by(
        *SORTS[data.get("sort") or "recent"]
    )
    page = Paginator(entries, PAGE_SIZE).get_page(request.GET.get("page"))

    params = request.GET.copy()
    params.pop("page", None)
    context = {
        "browse": form,
        "page": page,
        "statuses": CollectionEntry.Status.choices,
        "feedback": feedback,
        "invalid_status": invalid_status,
    }
    if page.has_previous():
        params["page"] = page.previous_page_number()
        context["previous_query"] = params.urlencode()
    if page.has_next():
        params["page"] = page.next_page_number()
        context["next_query"] = params.urlencode()
    params["page"] = page.number
    context["current_query"] = params.urlencode()
    template = (
        "collection/results.html" if _is_fragment(request) else "collection/index.html"
    )
    return render(request, template, context, status=422 if invalid_status else 200)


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
@vary_on_headers("HX-Request", "HX-History-Restore-Request")
@login_required
@require_safe
def index(request):
    return _collection_page(request)


@never_cache
@vary_on_headers("HX-Request", "HX-History-Restore-Request")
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
    template = (
        "collection/search_results.html"
        if _is_fragment(request)
        else "collection/search.html"
    )
    return render(request, template, context, status=status)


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


@never_cache
@login_required
@require_safe
def detail(request, pk):
    entry = get_object_or_404(_owner_entries(request), pk=pk)
    return render(request, "collection/detail.html", {"entry": entry})


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def edit(request, pk):
    if request.method == "POST":
        with transaction.atomic():
            entry = get_object_or_404(_owner_entries(request), pk=pk)
            form = EditEntryForm(request.POST, entry=entry)
            if form.is_valid():
                form.save()
                messages.success(request, "Game updated.")
                return redirect("collection:detail", pk=pk)
    else:
        entry = get_object_or_404(_owner_entries(request), pk=pk)
        form = EditEntryForm(entry=entry)
    return render(request, "collection/edit.html", {"entry": entry, "form": form})


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def delete(request, pk):
    entry = get_object_or_404(_owner_entries(request), pk=pk)
    if request.method == "POST":
        entry.delete()
        messages.success(request, "Game removed from your collection.")
        return redirect("collection:index")
    return render(request, "collection/delete.html", {"entry": entry})


@never_cache
@vary_on_headers("HX-Request", "HX-History-Restore-Request")
@login_required
@require_POST
def update_status(request, pk):
    entry = get_object_or_404(_owner_entries(request), pk=pk)
    form = StatusForm(request.POST)
    if not form.is_valid():
        return _collection_page(
            request, feedback="Choose a valid play status.", invalid_status=True
        )

    CollectionEntry.objects.filter(owner=request.user, pk=entry.pk).update(
        status=form.cleaned_data["status"]
    )
    if _is_fragment(request):
        return _collection_page(
            request, feedback=f"Play status updated for {entry.game.title}."
        )
    messages.success(request, f"Play status updated for {entry.game.title}.")
    return redirect(f"{reverse('collection:index')}?{request.GET.urlencode()}")
