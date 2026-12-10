from datetime import UTC, datetime
from unittest.mock import patch
from urllib.parse import urlsplit

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import Client, TestCase
from django.urls import reverse

from .models import RecoveryEmail

OLD_PASSWORD = "sample-password-123"
NEW_PASSWORD = "new-sample-password-789"


class RecoveryTests(TestCase):
    def test_unverified_address_gets_no_password_reset_email(self):
        get_user_model().objects.create_user(
            "unverified", email="unverified@example.test", password=OLD_PASSWORD
        )
        response = self.client.post(
            reverse("password_reset"), {"email": "unverified@example.test"}
        )
        self.assertRedirects(
            response, reverse("password_reset_done"), fetch_redirect_response=False
        )
        self.assertEqual(len(mail.outbox), 0)

    def _register(self, email=""):
        return self.client.post(
            reverse("signup"),
            {
                "username": "collector",
                "password1": OLD_PASSWORD,
                "password2": OLD_PASSWORD,
                "recovery_address": email,
            },
        )

    def _latest_link(self):
        return urlsplit(
            next(
                line
                for line in mail.outbox[-1].body.splitlines()
                if line.startswith("http")
            )
        ).path

    def _request_verification(self, address):
        self.assertRedirects(
            self.client.post(reverse("recovery_email"), {"email": address}),
            reverse("recovery_email"),
        )
        return self._latest_link()

    def test_signup_can_leave_email_blank_then_verify_and_reset_password(self):
        self.assertRedirects(self._register(), reverse("collection:index"))
        self.assertEqual(len(mail.outbox), 0)
        self.assertFalse(RecoveryEmail.objects.exists())
        link = self._request_verification("Player@Example.test")
        visitor = Client()
        reset = reverse("password_reset")
        reset_done = reverse("password_reset_done")
        self.assertRedirects(
            visitor.post(reset, {"email": "PLAYER@example.test"}), reset_done
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertContains(self.client.get(link), "Verify email")
        self.assertIsNone(RecoveryEmail.objects.get().verified_address)
        self.assertRedirects(self.client.post(link), reverse("recovery_email"))
        self.assertEqual(self.client.post(link).status_code, 400)

        self.assertRedirects(
            visitor.post(reset, {"email": "PLAYER@example.test"}), reset_done
        )
        self.assertEqual(mail.outbox[-1].to, ["player@example.test"])
        reset_link = self._latest_link()
        form_url = visitor.get(reset_link).url
        self.assertRedirects(
            visitor.post(
                form_url, {"new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD}
            ),
            reverse("password_reset_complete"),
        )
        self.assertTrue(visitor.login(username="collector", password=NEW_PASSWORD))
        self.assertFalse(visitor.login(username="collector", password=OLD_PASSWORD))
        self.assertContains(Client().get(reset_link), "already been used")

    def test_signup_can_send_verification_email_and_only_owner_can_confirm(self):
        self.assertRedirects(
            self._register("collector@example.test"), reverse("recovery_email")
        )
        link = self._latest_link()
        visitor = Client()
        self.assertEqual(visitor.get(link).status_code, 302)
        visitor.force_login(get_user_model().objects.create_user("other"))
        self.assertEqual(visitor.post(link).status_code, 400)
        self.assertIsNone(RecoveryEmail.objects.get().verified_address)
        self.assertRedirects(self.client.post(link), reverse("recovery_email"))

    def test_expired_and_superseded_verification_links_are_rejected(self):
        self._register("collector@example.test")
        first = self._latest_link()
        second = self._request_verification("replacement@example.test")
        self.assertEqual(self.client.post(first).status_code, 400)
        future = datetime.now(UTC).timestamp() + 25 * 3600
        with patch("django.core.signing.time.time", return_value=future):
            self.assertEqual(self.client.post(second).status_code, 400)
        self.assertIsNone(RecoveryEmail.objects.get().verified_address)

    def test_verified_recovery_addresses_are_unique(self):
        other = get_user_model().objects.create_user("other")
        RecoveryEmail.objects.create(owner=other, verified_address="owner@example.test")
        self._register("OWNER@example.test")
        self.assertContains(
            self.client.post(self._latest_link()),
            "This address could not be verified for this account.",
            status_code=409,
        )
        self.assertEqual(
            RecoveryEmail.objects.filter(verified_address="owner@example.test").count(),
            1,
        )

    def test_replaced_address_invalidates_existing_reset_links(self):
        self._register("old@example.test")
        self.client.post(self._latest_link())
        visitor = Client()
        reset = reverse("password_reset")
        visitor.post(reset, {"email": "old@example.test"})
        old_reset = self._latest_link()
        new_verification = self._request_verification("new@example.test")
        self.client.post(new_verification)
        self.assertContains(visitor.get(old_reset), "expired or has already been used")
        mail_count = len(mail.outbox)
        visitor.post(reset, {"email": "old@example.test"})
        self.assertEqual(len(mail.outbox), mail_count)
        visitor.post(reset, {"email": "new@example.test"})
        self.assertEqual(mail.outbox[-1].to, ["new@example.test"])
