from django import forms

from .models import CollectionEntry


class CatalogSearchForm(forms.Form):
    q = forms.CharField(label="Game title", max_length=120)

    def clean_q(self):
        title = self.cleaned_data["q"]
        if any(char in title for char in ('"', "\\", ";")) or not title.isprintable():
            raise forms.ValidationError("Remove quotes, backslashes, or semicolons.")
        return title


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
