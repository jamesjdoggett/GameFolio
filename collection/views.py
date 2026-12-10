from functools import wraps
from secrets import token_urlsafe
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import F
from django.db.models.functions import Lower
from django.http import FileResponse, Http404, HttpResponse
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
from .catalog_records import save_catalog_game
from .covers import CoverForm, delete_cover_after_commit
from .forms import (
    AddGameForm,
    CatalogSearchForm,
    CollectionBrowseForm,
    EditEntryForm,
    StatusForm,
)
from .models import (
    CollectionEntry,
    CollectionShare,
    Game,
    WishlistEntry,
)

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


def _interactive_login_required(view):
    protected_view = login_required(view)

    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated and _is_fragment(request):
            destination = (
                request.get_full_path()
                if request.method == "GET"
                else reverse("collection:index")
            )
            login_url = redirect_to_login(destination).url
            return HttpResponse(headers={"HX-Redirect": login_url})
        return protected_view(request, *args, **kwargs)

    return wrapped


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
@vary_on_headers("HX-Request", "HX-History-Restore-Request")
@_interactive_login_required
@require_safe
def index(request):
    return _collection_page(request)


@never_cache
@vary_on_headers("HX-Request", "HX-History-Restore-Request")
@_interactive_login_required
@require_safe
def search(request):
    form = CatalogSearchForm(request.GET if "q" in request.GET else None)
    context = {
        "form": form,
        "statuses": CollectionEntry.Status.choices,
        "demo_catalog": settings.IGDB_DEMO,
        "catalog_configured": bool(
            settings.IGDB_CLIENT_ID and settings.IGDB_CLIENT_SECRET
        ),
    }
    status = 200
    if form.is_bound and form.is_valid():
        title = form.cleaned_data["q"]
        page = form.cleaned_data["page"] or 1
        try:
            result = catalog.search_games(
                title, page=page, match=form.cleaned_data["match"] or "relevance"
            )
            games = result.games
            game_ids = [game["id"] for game in games]
            owned = set(
                _owner_entries(request)
                .filter(game__igdb_id__in=game_ids)
                .values_list("game__igdb_id", flat=True)
            )
            wished = set(
                _owner_wishlist(request)
                .filter(game__igdb_id__in=game_ids)
                .values_list("game__igdb_id", flat=True)
            )
            context["games"] = [
                {
                    **game,
                    "wishlist_state": (
                        "owned"
                        if game["id"] in owned
                        else "saved"
                        if game["id"] in wished
                        else ""
                    ),
                }
                for game in games
            ]
            context["searched"] = True
            context["search_page"] = page
            params = {"q": title, "match": result.match}
            search_url = reverse("collection:search")
            if page > 1:
                context["previous_search_url"] = (
                    f"{search_url}?{urlencode({**params, 'page': page - 1})}"
                )
            if result.has_next:
                context["next_search_url"] = (
                    f"{search_url}?{urlencode({**params, 'page': page + 1})}"
                )
        except catalog.CatalogNotConfigured:
            context["catalog_not_configured"] = True
            status = 503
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
        game = saved_game if record is None else save_catalog_game(record)
        created = _add_to_collection(
            request.user,
            game,
            status=form.cleaned_data["status"] or CollectionEntry.Status.NOT_STARTED,
            platform_ids=form.cleaned_data["platforms"],
        )

    messages.info(
        request,
        "Game added to your collection." if created else "That game is already saved.",
    )
    return redirect("collection:index")


def _add_to_collection(
    owner, game, *, status=CollectionEntry.Status.NOT_STARTED, platform_ids=()
):
    """Save the collection entry and remove its wishlist row inside the caller's transaction."""
    entry, created = CollectionEntry.objects.get_or_create(
        owner=owner, game=game, defaults={"status": status}
    )
    if created and platform_ids:
        entry.selected_platforms.set(game.platforms.filter(igdb_id__in=platform_ids))
    WishlistEntry.objects.filter(owner=owner, game=game).delete()
    return created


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
    if request.method == "POST":
        with transaction.atomic():
            entry = get_object_or_404(_owner_entries(request), pk=pk)
            entry.delete()
            delete_cover_after_commit(
                entry.custom_cover.storage, entry.custom_cover.name
            )
        messages.success(request, "Game removed from your collection.")
        return redirect("collection:index")
    entry = get_object_or_404(_owner_entries(request), pk=pk)
    return render(request, "collection/delete.html", {"entry": entry})


@never_cache
@vary_on_headers("HX-Request", "HX-History-Restore-Request")
@_interactive_login_required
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


def _owner_wishlist(request):
    return WishlistEntry.objects.filter(owner=request.user).select_related("game")


def _wishlist_page(request, *, feedback="", status=200):
    entries = list(_owner_wishlist(request).order_by("-added_at", "-pk"))
    template = (
        "wishlist/results.html" if _is_fragment(request) else "wishlist/index.html"
    )
    return render(
        request,
        template,
        {"entries": entries, "feedback": feedback, "failed": status >= 400},
        status=status,
    )


def _wishlist_updated(request, feedback):
    if _is_fragment(request):
        return _wishlist_page(request, feedback=feedback)
    messages.success(request, feedback)
    return redirect("collection:wishlist")


@never_cache
@vary_on_headers("HX-Request", "HX-History-Restore-Request")
@_interactive_login_required
@require_safe
def wishlist(request):
    return _wishlist_page(request)


@never_cache
@vary_on_headers("HX-Request", "HX-History-Restore-Request")
@_interactive_login_required
@require_POST
def wishlist_add(request, igdb_id):
    game = Game.objects.filter(igdb_id=igdb_id).first()
    record = None
    if game is None:
        try:
            record = catalog.find_game(igdb_id)
        except catalog.CatalogUnavailable:
            feedback = "The game catalog is temporarily unavailable. Try again shortly."
            if _is_fragment(request):
                return render(
                    request,
                    "wishlist/catalog_action.html",
                    {"game_id": igdb_id, "feedback": feedback},
                    status=503,
                )
            return render(
                request,
                "collection/search.html",
                {"form": CatalogSearchForm(), "unavailable": True},
                status=503,
            )
        if record is None or record["id"] != igdb_id:
            raise Http404("Game not found.")

    with transaction.atomic():
        if record is not None:
            game = Game.objects.filter(igdb_id=igdb_id).first()
            if game is None:
                game = save_catalog_game(record)
        owned = _owner_entries(request).filter(game=game).exists()
        if owned:
            feedback = "That game is already in your collection."
        else:
            _, created = WishlistEntry.objects.get_or_create(
                owner=request.user, game=game
            )
            feedback = (
                "Added to your wishlist."
                if created
                else "That game is already on your wishlist."
            )

    if _is_fragment(request):
        return render(
            request,
            "wishlist/catalog_action.html",
            {
                "game_id": igdb_id,
                "state": "owned" if owned else "saved",
                "feedback": feedback,
            },
        )
    messages.info(request, feedback)
    return redirect("collection:index" if owned else "collection:wishlist")


@never_cache
@vary_on_headers("HX-Request", "HX-History-Restore-Request")
@_interactive_login_required
@require_POST
def wishlist_remove(request, pk):
    entry = get_object_or_404(_owner_wishlist(request), pk=pk)
    entry.delete()
    return _wishlist_updated(request, f"Removed {entry.game.title} from your wishlist.")


@never_cache
@vary_on_headers("HX-Request", "HX-History-Restore-Request")
@_interactive_login_required
@require_POST
def wishlist_move(request, pk):
    try:
        with transaction.atomic():
            entry = get_object_or_404(_owner_wishlist(request), pk=pk)
            _add_to_collection(request.user, entry.game)
    except IntegrityError:
        return _wishlist_page(
            request, feedback="The game could not be moved. Try again.", status=422
        )
    return _wishlist_updated(request, f"Moved {entry.game.title} to your collection.")


@never_cache
@require_safe
def shared_collection(request, token):
    owner_id = (
        CollectionShare.objects.filter(token=token)
        .values_list("owner_id", flat=True)
        .first()
    )
    games = {}
    if owner_id is not None:
        rows = (
            CollectionEntry.objects.filter(owner_id=owner_id)
            .order_by(Lower("game__title"), "pk", "selected_platforms__name")
            .values_list("pk", "game__title", "selected_platforms__name")
        )
        for entry_id, title, platform in rows:
            game = games.setdefault(entry_id, {"title": title, "platforms": []})
            if platform:
                game["platforms"].append(platform)
    response = render(
        request,
        "sharing/public.html",
        {
            "available": owner_id is not None,
            "games": games.values(),
            "public_share": True,
        },
        status=200 if owner_id is not None else 404,
    )
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    return response


@never_cache
@login_required
@require_safe
def sharing(request):
    share = CollectionShare.objects.filter(owner=request.user).first()
    url = (
        request.build_absolute_uri(reverse("collection:shared", args=[share.token]))
        if share
        else ""
    )
    return render(request, "sharing/settings.html", {"share_url": url})


@never_cache
@login_required
@require_POST
def sharing_enable(request):
    CollectionShare.objects.get_or_create(
        owner=request.user, defaults={"token": lambda: token_urlsafe(32)}
    )
    return redirect("collection:sharing")


@never_cache
@login_required
@require_POST
def sharing_disable(request):
    CollectionShare.objects.filter(owner=request.user).delete()
    return redirect("collection:sharing")


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def cover_edit(request, pk):
    entry = get_object_or_404(_owner_entries(request), pk=pk)
    form = (
        CoverForm(request.POST, request.FILES)
        if request.method == "POST"
        else CoverForm()
    )
    if request.method == "POST" and form.is_valid():
        upload = form.cleaned_data["cover"]
        new_name = ""
        storage = entry.custom_cover.storage
        try:
            with transaction.atomic():
                entry = get_object_or_404(_owner_entries(request), pk=pk)
                old_name = entry.custom_cover.name
                entry.custom_cover.save(upload.name, upload, save=False)
                new_name = entry.custom_cover.name
                entry.save(update_fields=["custom_cover"])
                delete_cover_after_commit(storage, old_name)
        except Exception:
            if new_name:
                storage.delete(new_name)
            raise
        messages.success(request, "Custom cover saved.")
        return redirect("collection:detail", pk=pk)
    return render(request, "collection/cover_edit.html", {"entry": entry, "form": form})


@never_cache
@login_required
@require_POST
def cover_remove(request, pk):
    with transaction.atomic():
        entry = get_object_or_404(_owner_entries(request), pk=pk)
        cover = entry.custom_cover
        entry.custom_cover = ""
        entry.save(update_fields=["custom_cover"])
        delete_cover_after_commit(cover.storage, cover.name)
    messages.success(request, "Custom cover removed.")
    return redirect("collection:detail", pk=pk)


@never_cache
@login_required
@require_safe
def cover_image(request, pk):
    entry = get_object_or_404(_owner_entries(request), pk=pk)
    if not entry.custom_cover:
        raise Http404("Cover not found.")
    try:
        source = entry.custom_cover.open("rb")
    except FileNotFoundError as error:
        raise Http404("Cover not found.") from error
    return FileResponse(source, content_type="image/webp")
