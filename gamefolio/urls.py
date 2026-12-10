from django.contrib.auth import views as auth_views
from django.urls import include, path

from collection import accounts

urlpatterns = [
    path("accounts/signup/", accounts.signup, name="signup"),
    path("accounts/login/", auth_views.LoginView.as_view(), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("accounts/recovery/", accounts.recovery_email, name="recovery_email"),
    path(
        "accounts/recovery/verify/<str:token>/",
        accounts.recovery_verify,
        name="recovery_verify",
    ),
    path(
        "accounts/password-reset/",
        auth_views.PasswordResetView.as_view(
            form_class=accounts.VerifiedPasswordResetForm,
            token_generator=accounts.recovery_password_reset_token,
        ),
        name="password_reset",
    ),
    path(
        "accounts/password-reset/sent/",
        auth_views.PasswordResetDoneView.as_view(),
        name="password_reset_done",
    ),
    path(
        "accounts/password-reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            token_generator=accounts.recovery_password_reset_token
        ),
        name="password_reset_confirm",
    ),
    path(
        "accounts/password-reset/complete/",
        auth_views.PasswordResetCompleteView.as_view(),
        name="password_reset_complete",
    ),
    path("", include("collection.urls")),
]
