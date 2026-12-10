from io import BytesIO
from pathlib import Path
from uuid import uuid4

from django import forms
from django.core.files.base import ContentFile
from django.db import transaction
from PIL import Image, ImageOps

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_IMAGE_SIDE = 4096
SAVED_IMAGE_SIDE = 1600
FORMATS = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP"}


class CoverForm(forms.Form):
    cover = forms.FileField(
        label="Cover image",
        widget=forms.ClearableFileInput(
            attrs={"accept": "image/jpeg,image/png,image/webp", "class": "file-input"}
        ),
        help_text="Single-frame JPEG, PNG, or WebP. Up to 5 MiB and 4096 pixels per side.",
    )

    def clean_cover(self):
        upload = self.cleaned_data["cover"]
        if upload.size > MAX_UPLOAD_BYTES:
            raise forms.ValidationError("The cover must be 5 MiB or smaller.")
        expected = FORMATS.get(Path(upload.name).suffix.lower())
        if expected is None:
            raise forms.ValidationError("Choose a JPEG, PNG, or WebP file.")

        try:
            with Image.open(upload, formats=[expected]) as image:
                if max(image.size) > MAX_IMAGE_SIDE:
                    raise forms.ValidationError(
                        "The cover must be at most 4096 pixels per side."
                    )
                if getattr(image, "n_frames", 1) != 1:
                    raise forms.ValidationError("Choose a single-frame image.")
                image.verify()
            upload.seek(0)
            with Image.open(upload, formats=[expected]) as image:
                image = ImageOps.exif_transpose(image).convert("RGBA")
                image.thumbnail(
                    (SAVED_IMAGE_SIDE, SAVED_IMAGE_SIDE), Image.Resampling.LANCZOS
                )
                output = BytesIO()
                image.save(output, format="WEBP", quality=85)
        except (
            OSError,
            ValueError,
            SyntaxError,
            Image.DecompressionBombError,
        ) as error:
            raise forms.ValidationError(
                "The file could not be decoded as the selected image type."
            ) from error
        return ContentFile(output.getvalue(), name=f"{uuid4().hex}.webp")


def delete_cover_after_commit(storage, name):
    if name:
        transaction.on_commit(lambda: storage.delete(name), robust=True)
