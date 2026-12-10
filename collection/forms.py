from decimal import Decimal

from django import forms
from django.db.models import Q

from .catalog import MAX_SEARCH_PAGE
from .models import CollectionEntry, Genre, Platform


class CatalogSearchForm(forms.Form):
    q = forms.CharField(label="Game title", max_length=120)
    page = forms.IntegerField(required=False, min_value=1, max_value=MAX_SEARCH_PAGE)
    match = forms.ChoiceField(
        required=False,
        choices=[("relevance", "Relevance"), ("contains", "Title contains")],
    )

    def clean_q(self):
        title = self.cleaned_data["q"]
        if any(char in title for char in ('"', "\\", ";")) or not title.isprintable():
            raise forms.ValidationError("Remove quotes, backslashes, or semicolons.")
        return " ".join(title.split())


class AddGameForm(forms.Form):
    platforms = forms.TypedMultipleChoiceField(coerce=int, required=False)
    status = forms.ChoiceField(
        choices=CollectionEntry.Status.choices,
        required=False,
    )

    def __init__(self, *args, platforms, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["platforms"].choices = [
            (platform["id"], platform["name"]) for platform in platforms
        ]


class StatusForm(forms.Form):
    status = forms.ChoiceField(choices=CollectionEntry.Status.choices)


class EditEntryForm(StatusForm):
    platforms = forms.ModelMultipleChoiceField(
        queryset=Platform.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )
    rating = forms.DecimalField(
        required=False,
        min_value=1,
        max_value=10,
        step_size=Decimal("0.5"),
        help_text="Optional, from 1 to 10 in half-point increments.",
    )
    review = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 5}))

    def __init__(self, *args, entry, **kwargs):
        self.entry = entry
        super().__init__(
            *args,
            initial={
                "status": entry.status,
                "platforms": entry.selected_platforms.all(),
                "rating": entry.rating,
                "review": entry.review,
            },
            **kwargs,
        )
        self.fields["platforms"].queryset = Platform.objects.filter(
            Q(pk__in=entry.game.platforms.all())
            | Q(pk__in=entry.selected_platforms.all())
        ).order_by("name", "pk")

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("review") and "rating" in cleaned and cleaned["rating"] is None:
            self.add_error("rating", "Keep a rating or remove the written review.")
        return cleaned

    def save(self):
        data = self.cleaned_data
        entry = self.entry
        steps = int(data["rating"] * 2) if data["rating"] is not None else None
        if steps != entry.rating_steps:
            entry.rated_status = data["status"] if steps is not None else ""
        entry.rating_steps = steps
        entry.status = data["status"]
        entry.review = data["review"]
        entry.save(update_fields=["status", "rating_steps", "rated_status", "review"])
        entry.selected_platforms.set(data["platforms"])


class CollectionBrowseForm(forms.Form):
    q = forms.CharField(label="Find a saved game", max_length=120, required=False)
    genre = forms.ModelChoiceField(
        queryset=Genre.objects.none(), empty_label="All genres", required=False
    )
    platform = forms.ModelChoiceField(
        queryset=Platform.objects.none(), empty_label="All platforms", required=False
    )
    status = forms.ChoiceField(
        label="Play status",
        choices=[("", "All statuses"), *CollectionEntry.Status.choices],
        required=False,
    )
    sort = forms.ChoiceField(
        choices=[
            ("recent", "Recently added"),
            ("title", "Title A–Z"),
            ("rating", "Highest rated"),
        ],
        required=False,
    )

    def __init__(self, *args, entries, **kwargs):
        super().__init__(*args, initial={"sort": "recent"}, **kwargs)
        self.fields["genre"].queryset = Genre.objects.filter(
            pk__in=entries.values("game__genres")
        ).order_by("name", "pk")
        self.fields["platform"].queryset = Platform.objects.filter(
            pk__in=entries.values("selected_platforms")
        ).order_by("name", "pk")
