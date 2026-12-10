import logging
from uuid import uuid4

from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordResetForm, UserCreationForm
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core import signing
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.db.models import F
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .models import RecoveryEmail

logger = logging.getLogger(__name__)
VERIFICATION_SALT = "gamefolio.recovery-email"
VERIFICATION_MAX_AGE = 24 * 60 * 60


class SignupForm(UserCreationForm):
    recovery_address = forms.EmailField(
        label="Recovery email",
        required=False,
        max_length=254,
        help_text="Optional. Verify this address to use password recovery.",
    )


class RecoveryEmailForm(forms.Form):
    email = forms.EmailField(label="Recovery email", max_length=254)


class VerifiedPasswordResetForm(PasswordResetForm):
    def get_users(self, email):
        users = (
            get_user_model()
            .objects.filter(
                is_active=True, recovery_email__verified_address=email.lower()
            )
            .select_related("recovery_email")
        )
        return (user for user in users if user.has_usable_password())

    def send_mail(
        self,
        subject_template_name,
        email_template_name,
        context,
        from_email,
        to_email,
        html_email_template_name=None,
    ):
        address = context["user"].recovery_email.verified_address
        super().send_mail(
            subject_template_name,
            email_template_name,
            {**context, "email": address},
            from_email,
            address,
            html_email_template_name,
        )


class RecoveryPasswordResetToken(PasswordResetTokenGenerator):
    def _make_hash_value(self, user, timestamp):
        profile = getattr(user, "recovery_email", None)
        address = profile.verified_address if profile else None
        challenge = profile.challenge if profile else None
        return f"{super()._make_hash_value(user, timestamp)}:{address}:{challenge}"


recovery_password_reset_token = RecoveryPasswordResetToken()


def _send_verification(request, address):
    profile, _ = RecoveryEmail.objects.update_or_create(
        owner=request.user,
        defaults={"pending_address": address.lower(), "challenge": uuid4()},
    )
    token = signing.dumps(
        [request.user.pk, str(profile.challenge)], salt=VERIFICATION_SALT
    )
    url = request.build_absolute_uri(reverse("recovery_verify", args=[token]))
    try:
        send_mail(
            "Verify your GameFolio recovery email",
            f"Open this link to verify your recovery email:\n{url}\n\n"
            "The link expires in 24 hours. If you did not request it, ignore this email.",
            settings.DEFAULT_FROM_EMAIL,
            [profile.pending_address],
        )
    except OSError:
        logger.exception(
            "Could not send recovery verification for user %s", request.user.pk
        )
        messages.error(
            request, "Verification email could not be sent. Try again shortly."
        )
    else:
        messages.success(request, "Check your email for the verification link.")


@never_cache
@require_http_methods(["GET", "POST"])
def signup(request):
    if request.user.is_authenticated:
        return redirect("collection:index")
    form = SignupForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        if address := form.cleaned_data["recovery_address"]:
            _send_verification(request, address)
            return redirect("recovery_email")
        return redirect("collection:index")
    return render(request, "registration/signup.html", {"form": form})


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def recovery_email(request):
    form = RecoveryEmailForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        _send_verification(request, form.cleaned_data["email"])
        return redirect("recovery_email")
    profile = RecoveryEmail.objects.filter(owner=request.user).first()
    return render(
        request, "registration/recovery_email.html", {"form": form, "profile": profile}
    )


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def recovery_verify(request, token):
    try:
        owner_id, challenge = signing.loads(
            token, salt=VERIFICATION_SALT, max_age=VERIFICATION_MAX_AGE
        )
    except signing.BadSignature:
        return render(request, "registration/recovery_verify.html", status=400)

    candidates = RecoveryEmail.objects.filter(
        owner=request.user, owner_id=owner_id, challenge=challenge
    ).exclude(pending_address="")
    if request.method == "POST":
        try:
            with transaction.atomic():
                verified = candidates.update(
                    verified_address=F("pending_address"),
                    pending_address="",
                    challenge=uuid4(),
                )
        except IntegrityError:
            return render(
                request,
                "registration/recovery_verify.html",
                {"address_conflict": True},
                status=409,
            )
        if verified:
            messages.success(request, "Recovery email verified.")
            return redirect("recovery_email")
    elif profile := candidates.first():
        return render(
            request,
            "registration/recovery_verify.html",
            {"address": profile.pending_address},
        )
    return render(request, "registration/recovery_verify.html", status=400)
