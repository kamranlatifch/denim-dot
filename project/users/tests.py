

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.utils import timezone

from project.users import otp
from project.users.models import LoginOTP


class StaffOTPLoginTests(TestCase):
    REQUEST = "/api/v1/users/otp/request/"
    VERIFY = "/api/v1/users/otp/verify/"

    def setUp(self):
        User = get_user_model()
        self.staff = User.objects.create_user("owner@denimdot.pk", is_staff=True)
        self.customer = User.objects.create_user("buyer@example.com")

    def _code_from_mail(self):
        return mail.outbox[-1].body.split("code is ")[1][:6]

    def test_staff_gets_code_and_can_log_in(self):
        res = self.client.post(self.REQUEST, {"email": "OWNER@denimdot.pk"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        res = self.client.post(self.VERIFY, {"email": "owner@denimdot.pk", "code": self._code_from_mail()})
        self.assertEqual(res.status_code, 200)
        self.assertIn("access", res.json())
        self.assertIn("refresh", res.json())

    def test_code_is_single_use(self):
        self.client.post(self.REQUEST, {"email": "owner@denimdot.pk"})
        code = self._code_from_mail()
        self.assertEqual(self.client.post(self.VERIFY, {"email": "owner@denimdot.pk", "code": code}).status_code, 200)
        self.assertEqual(self.client.post(self.VERIFY, {"email": "owner@denimdot.pk", "code": code}).status_code, 400)

    def test_non_staff_and_unknown_get_same_response_and_no_email(self):
        ok = self.client.post(self.REQUEST, {"email": "owner@denimdot.pk"}).json()
        mail.outbox.clear()
        for email in ("buyer@example.com", "nobody@example.com"):
            res = self.client.post(self.REQUEST, {"email": email})
            self.assertEqual(res.json(), ok)
        self.assertEqual(len(mail.outbox), 0)

    def test_wrong_code_locks_after_max_attempts(self):
        self.client.post(self.REQUEST, {"email": "owner@denimdot.pk"})
        good = self._code_from_mail()
        bad = "000000" if good != "000000" else "111111"
        for _ in range(otp.OTP_MAX_ATTEMPTS):
            self.assertEqual(self.client.post(self.VERIFY, {"email": "owner@denimdot.pk", "code": bad}).status_code, 400)
        self.assertEqual(self.client.post(self.VERIFY, {"email": "owner@denimdot.pk", "code": good}).status_code, 400)

    def test_expired_code_rejected(self):
        self.client.post(self.REQUEST, {"email": "owner@denimdot.pk"})
        LoginOTP.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        res = self.client.post(self.VERIFY, {"email": "owner@denimdot.pk", "code": self._code_from_mail()})
        self.assertEqual(res.status_code, 400)

    def test_resend_cooldown_and_new_code_invalidates_old(self):
        self.client.post(self.REQUEST, {"email": "owner@denimdot.pk"})
        self.client.post(self.REQUEST, {"email": "owner@denimdot.pk"})
        self.assertEqual(len(mail.outbox), 1)  # second request inside the cooldown is ignored
        LoginOTP.objects.update(created_at=timezone.now() - otp.OTP_RESEND_COOLDOWN - timedelta(seconds=1))
        self.client.post(self.REQUEST, {"email": "owner@denimdot.pk"})
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(LoginOTP.objects.filter(used_at__isnull=True).count(), 1)

    def test_inactive_staff_cannot_log_in(self):
        self.staff.is_active = False
        self.staff.save()
        self.client.post(self.REQUEST, {"email": "owner@denimdot.pk"})
        self.assertEqual(len(mail.outbox), 0)
