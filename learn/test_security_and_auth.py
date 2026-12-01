import json
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from learn import ratelimit
from learn.models import Classroom, Learner, RateLimitRecord

User = get_user_model()


def make_csrf_client():
    c = Client(enforce_csrf_checks=True)
    c.get("/api/session/")
    return c


def post_json(client, url, data=None, **extra):
    token = client.cookies.get("csrftoken").value if "csrftoken" in client.cookies else ""
    headers = {"HTTP_X_CSRFTOKEN": token, **extra}
    return client.post(url, json.dumps(data or {}), content_type="application/json", **headers)


class SecurityAndAuthTests(TestCase):
    def setUp(self):
        RateLimitRecord.objects.all().delete()
        self.teacher_password = "Teacher-Pass-123!"
        self.teacher = User.objects.create_user(
            username="teacher_sec",
            email="teacher_sec@example.com",
            password=self.teacher_password,
            is_active=True,
        )
        self.admin_password = "Admin-Pass-123!"
        self.admin = User.objects.create_superuser(
            username="admin_sec",
            email="admin_sec@example.com",
            password=self.admin_password,
        )

    def test_login_no_user_enumeration(self):
        """Unknown username, wrong password, and inactive user return identical 401."""
        c = make_csrf_client()

        # 1. Unknown user
        r1 = post_json(c, "/api/auth/login/", {"username": "non_existent_user", "password": "wrongpassword123"})
        self.assertEqual(r1.status_code, 401)
        self.assertEqual(r1.json(), {"error": "Wrong username or password."})

        # 2. Existing user, wrong password
        r2 = post_json(c, "/api/auth/login/", {"username": self.teacher.username, "password": "wrongpassword123"})
        self.assertEqual(r2.status_code, 401)
        self.assertEqual(r2.json(), {"error": "Wrong username or password."})

        # 3. Inactive user, correct password
        self.teacher.is_active = False
        self.teacher.save()
        r3 = post_json(c, "/api/auth/login/", {"username": self.teacher.username, "password": self.teacher_password})
        self.assertEqual(r3.status_code, 401)
        self.assertEqual(r3.json(), {"error": "Wrong username or password."})

    def test_login_rate_limiting_per_account(self):
        """5 failed login attempts lock the account for 15 minutes, returning 429."""
        c = make_csrf_client()

        for _ in range(5):
            r = post_json(c, "/api/auth/login/", {"username": self.teacher.username, "password": "wrongpassword123"})
            self.assertEqual(r.status_code, 401)

        # 6th attempt should be locked out
        r6 = post_json(c, "/api/auth/login/", {"username": self.teacher.username, "password": "wrongpassword123"})
        self.assertEqual(r6.status_code, 429)
        self.assertIn("Retry-After", r6.headers)
        self.assertIn("Too many attempts", r6.json()["error"])

    def test_login_ip_wide_rate_limiting(self):
        """20 failures from one IP across different users triggers IP-wide lockout."""
        c = make_csrf_client()

        # 20 attempts on different users
        for i in range(20):
            r = post_json(c, "/api/auth/login/", {"username": f"user_{i}", "password": "wrongpassword123"})
            self.assertEqual(r.status_code, 401)

        # 21st attempt should be locked out by IP
        r21 = post_json(c, "/api/auth/login/", {"username": "yet_another_user", "password": "wrongpassword123"})
        self.assertEqual(r21.status_code, 429)

    def test_login_success_clears_failures(self):
        """Successful login resets the account failure counter."""
        c = make_csrf_client()

        # 3 failures
        for _ in range(3):
            r = post_json(c, "/api/auth/login/", {"username": self.teacher.username, "password": "wrongpassword123"})
            self.assertEqual(r.status_code, 401)

        # 1 success
        r_ok = post_json(c, "/api/auth/login/", {"username": self.teacher.username, "password": self.teacher_password})
        self.assertEqual(r_ok.status_code, 200)

        # Check records for this account are cleared
        acc_hash = ratelimit.hash_account(self.teacher.username)
        self.assertFalse(RateLimitRecord.objects.filter(account_hash=acc_hash).exists())

    def test_session_duration_and_remember_me(self):
        """Normal login sets 8-hour expiry; remember_me sets 14-day expiry."""
        # 1. Normal login
        c1 = make_csrf_client()
        r1 = post_json(c1, "/api/auth/login/", {"username": self.teacher.username, "password": self.teacher_password})
        self.assertEqual(r1.status_code, 200)
        session1 = c1.session
        self.assertEqual(session1.get_expiry_age(), 28800)

        # 2. Remember me login
        c2 = make_csrf_client()
        r2 = post_json(c2, "/api/auth/login/", {
            "username": self.teacher.username,
            "password": self.teacher_password,
            "remember_me": True,
        })
        self.assertEqual(r2.status_code, 200)
        session2 = c2.session
        self.assertEqual(session2.get_expiry_age(), 1209600)

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        EMAIL_HOST="smtp.example.com",
        SITE_URL="http://testsite.com",
        SYNC_AUTH_EMAILS=True,
    )
    def test_forgot_password_no_enumeration_and_link_structure(self):
        """Forgot password response is identical for existing/non-existing; valid email contains #uid.token."""
        c = make_csrf_client()

        # 1. Non-existent user
        r_unknown = post_json(c, "/api/auth/forgot/", {"login": "nobody@example.com"})
        self.assertEqual(r_unknown.status_code, 200)
        self.assertTrue(r_unknown.json()["ok"])
        self.assertTrue(r_unknown.json()["email_configured"])
        self.assertEqual(len(mail.outbox), 0)

        # 2. Existing active teacher with email
        r_teacher = post_json(c, "/api/auth/forgot/", {"login": self.teacher.username})
        self.assertEqual(r_teacher.status_code, 200)
        self.assertEqual(r_teacher.json(), r_unknown.json())
        self.assertEqual(len(mail.outbox), 1)

        sent_mail = mail.outbox[0]
        self.assertEqual(sent_mail.to, [self.teacher.email])
        self.assertIn("http://testsite.com/teacher/reset#", sent_mail.body)

        # 3. Demo and dev accounts are ignored
        User.objects.create_user(username="demo_teacher", email="demo@example.com", password="demo-password")
        post_json(c, "/api/auth/forgot/", {"login": "demo_teacher"})
        self.assertEqual(len(mail.outbox), 1)  # No new email sent

    @override_settings(SITE_URL="http://testsite.com")
    def test_reset_password_flow(self):
        """Token resets password, clears other sessions, and clears account lockout."""
        c = make_csrf_client()

        # Lock out the account with failed attempts
        for _ in range(5):
            post_json(c, "/api/auth/login/", {"username": self.teacher.username, "password": "badpassword123"})
        self.assertEqual(
            post_json(c, "/api/auth/login/", {"username": self.teacher.username, "password": "badpassword123"}).status_code,
            429,
        )

        uid = urlsafe_base64_encode(force_bytes(self.teacher.pk))
        token = default_token_generator.make_token(self.teacher)

        # 1. Invalid token rejected
        r_bad = post_json(c, "/api/auth/reset/", {
            "uid": uid,
            "token": "invalid-token",
            "password": "New-Password-999!",
        })
        self.assertEqual(r_bad.status_code, 400)

        # 2. Valid token resets password
        new_pw = "BrandNew-Password-123!"
        r_ok = post_json(c, "/api/auth/reset/", {
            "uid": uid,
            "token": token,
            "password": new_pw,
        })
        self.assertEqual(r_ok.status_code, 200)

        # Lockout is now cleared and new password works
        r_login = post_json(c, "/api/auth/login/", {"username": self.teacher.username, "password": new_pw})
        self.assertEqual(r_login.status_code, 200)

        # Same token cannot be reused
        r_reuse = post_json(c, "/api/auth/reset/", {
            "uid": uid,
            "token": token,
            "password": "Another-New-Password-456!",
        })
        self.assertEqual(r_reuse.status_code, 400)

    def test_auth_account_page(self):
        """Account endpoint updates email and password with current password verification."""
        c = make_csrf_client()

        # 1. Unauthorized access
        r_unauth = c.get("/api/auth/account/")
        self.assertEqual(r_unauth.status_code, 401)

        # Login
        post_json(c, "/api/auth/login/", {"username": self.teacher.username, "password": self.teacher_password})

        # 2. GET returns details
        r_get = c.get("/api/auth/account/")
        self.assertEqual(r_get.status_code, 200)
        self.assertEqual(r_get.json()["username"], self.teacher.username)
        self.assertEqual(r_get.json()["email"], self.teacher.email)

        # 3. Wrong current password fails
        r_wrong_pw = post_json(c, "/api/auth/account/", {
            "current_password": "WrongPassword!",
            "password": "NewPassword-123!",
        })
        self.assertEqual(r_wrong_pw.status_code, 400)

        # 4. Valid update
        new_pw = "SuperSecure-Password-777!"
        r_update = post_json(c, "/api/auth/account/", {
            "current_password": self.teacher_password,
            "password": new_pw,
            "email": "updated_sec@example.com",
        })
        self.assertEqual(r_update.status_code, 200)

        # Current session remains valid
        r_still_logged = c.get("/api/auth/account/")
        self.assertEqual(r_still_logged.status_code, 200)
        self.assertEqual(r_still_logged.json()["email"], "updated_sec@example.com")

        # 5. Duplicate email check
        r_dup = post_json(c, "/api/auth/account/", {
            "current_password": new_pw,
            "email": self.admin.email,
        })
        self.assertEqual(r_dup.status_code, 400)
        self.assertIn("already exists", r_dup.json()["error"])

    @override_settings(TEACHER_CODE="classcode123")
    def test_teacher_registration_validation_and_rate_limit(self):
        """Teacher registration requires valid email and locks after 5 wrong code attempts."""
        c = make_csrf_client()

        # 1. Missing email
        r_no_email = post_json(c, "/api/auth/register/", {
            "username": "new_teacher_1",
            "password": "Password-1234!",
            "code": "classcode123",
        })
        self.assertEqual(r_no_email.status_code, 400)

        # 2. Invalid email format
        r_bad_email = post_json(c, "/api/auth/register/", {
            "username": "new_teacher_1",
            "email": "not-an-email",
            "password": "Password-1234!",
            "code": "classcode123",
        })
        self.assertEqual(r_bad_email.status_code, 400)

        # 3. Wrong teacher code
        for _ in range(5):
            r_wrong_code = post_json(c, "/api/auth/register/", {
                "username": "new_teacher_1",
                "email": "teacher1@example.com",
                "password": "Password-1234!",
                "code": "wrong_code",
            })
            self.assertEqual(r_wrong_code.status_code, 403)

        # 6th wrong attempt rate limited
        r_limit = post_json(c, "/api/auth/register/", {
            "username": "new_teacher_1",
            "email": "teacher1@example.com",
            "password": "Password-1234!",
            "code": "wrong_code",
        })
        self.assertEqual(r_limit.status_code, 429)

    def test_learner_class_code_rate_limit(self):
        """Learner class code allows at least 60 wrong attempts before rate limiting."""
        c = make_csrf_client()

        # 60 wrong code attempts should be allowed (returns 400, not 429)
        for _ in range(60):
            r = post_json(c, "/api/learner/start/", {
                "name": "Student",
                "grade": 4,
                "code": "NONEXISTENT",
            })
            self.assertEqual(r.status_code, 400)

        # Exceeding 80 attempts triggers 429
        for _ in range(20):
            post_json(c, "/api/learner/start/", {
                "name": "Student",
                "grade": 4,
                "code": "NONEXISTENT",
            })
        r_blocked = post_json(c, "/api/learner/start/", {
            "name": "Student",
            "grade": 4,
            "code": "NONEXISTENT",
        })
        self.assertEqual(r_blocked.status_code, 429)

    def test_trusted_proxy_header(self):
        """X-Forwarded-For is ignored unless TRUSTED_PROXY is enabled, and with TRUSTED_PROXY=1 takes LAST entry."""
        class DummyRequest:
            def __init__(self, remote_addr, forwarded=None):
                self.META = {"REMOTE_ADDR": remote_addr}
                if forwarded:
                    self.META["HTTP_X_FORWARDED_FOR"] = forwarded

        req = DummyRequest("127.0.0.1", "client_spoofed_ip, 203.0.113.195")

        with override_settings(TRUSTED_PROXY=False):
            self.assertEqual(ratelimit.get_client_ip(req), "127.0.0.1")

        with override_settings(TRUSTED_PROXY=True):
            self.assertEqual(ratelimit.get_client_ip(req), "203.0.113.195")

    def test_ratelimit_window_and_lock_expiration_resets(self):
        """Failures reset after window expires, and after a lock expires (does not relock immediately)."""
        from datetime import timedelta
        from django.utils import timezone

        now = timezone.now()
        # 1. Simulate 3 failures 20 minutes ago (window = 900s = 15 min)
        ratelimit.record_failure("test_scope", "user1", max_failures=5, lock_duration_sec=900)
        rec = RateLimitRecord.objects.get(scope="test_scope")
        rec.first_failure = now - timedelta(seconds=1200)
        rec.save()

        # Recording failure now should reset window and have failures=1, not 2
        ratelimit.record_failure("test_scope", "user1", max_failures=5, lock_duration_sec=900)
        rec.refresh_from_db()
        self.assertEqual(rec.failures, 1)

        # 2. Simulate expired lock: record was locked until 5 minutes ago
        rec.locked_until = now - timedelta(minutes=5)
        rec.failures = 5
        rec.save()

        # One new wrong try should start again, NOT relock immediately
        ratelimit.record_failure("test_scope", "user1", max_failures=5, lock_duration_sec=900)
        rec.refresh_from_db()
        self.assertIsNone(rec.locked_until)
        self.assertEqual(rec.failures, 1)

    def test_ratelimit_reserve_attempt_concurrency(self):
        """reserve_attempt reserves attempt atomically before authenticate; locks at max_failures."""
        # 5 allowed attempts
        for i in range(5):
            allowed, retry = ratelimit.reserve_attempt("test_res", "id1", max_failures=5, lock_duration_sec=900)
            self.assertTrue(allowed, f"Attempt {i+1} should be allowed")

        # 6th attempt rejected
        allowed, retry = ratelimit.reserve_attempt("test_res", "id1", max_failures=5, lock_duration_sec=900)
        self.assertFalse(allowed)
        self.assertGreater(retry, 0)

    def test_demo_and_dev_accounts_cannot_change_password(self):
        """auth_account returns 403 on POST for demo_teacher, dev_teacher, dev_admin, and GET returns read_only."""
        demo_u = User.objects.create_user(username="demo_teacher", password="demo-password")
        c = make_csrf_client()
        c.force_login(demo_u)

        # GET returns read_only=True
        r_get = c.get("/api/auth/account/")
        self.assertEqual(r_get.status_code, 200)
        self.assertTrue(r_get.json().get("read_only"))

        # POST returns 403
        r_post = post_json(c, "/api/auth/account/", {
            "current_password": "demo-password",
            "password": "New-Password-12345!",
        })
        self.assertEqual(r_post.status_code, 403)

    def test_security_headers_updated_csp_and_hsts(self):
        """CSP removes unsafe-inline from script-src and translate.google from media-src, adds object-src, base-uri, form-action."""
        c = Client()
        response = c.get("/api/session/")
        csp = response.headers["Content-Security-Policy"]
        self.assertNotIn("'unsafe-inline'", csp.split("script-src")[1].split(";")[0])
        self.assertNotIn("https://translate.google.com", csp)
        self.assertIn("object-src 'none'", csp)
        self.assertIn("base-uri 'self'", csp)
        self.assertIn("form-action 'self'", csp)

        # HSTS check
        self.assertFalse(hasattr(settings, "SECURE_HSTS_INCLUDE_SUBDOMAINS") and settings.SECURE_HSTS_INCLUDE_SUBDOMAINS)
        self.assertFalse(hasattr(settings, "SECURE_HSTS_PRELOAD") and settings.SECURE_HSTS_PRELOAD)

    def test_data_md_accurate_to_codebase(self):
        """docs/DATA.md contains exact topic keys and item counts matching the code."""
        import os
        from engine import content, mathgen

        data_md_path = os.path.join(settings.BASE_DIR, "docs", "DATA.md")
        with open(data_md_path, "r", encoding="utf-8") as f:
            content_text = f.read()

        # Check relative links (no file:///P:/)
        self.assertNotIn("file:///P:/", content_text)

        # Check exact mathgen topics
        for topic in mathgen.TOPICS:
            self.assertIn(topic, content_text)

        # Ensure no invented topic names
        self.assertNotIn("maths.mult", content_text)
        self.assertNotIn("maths.dec", content_text)
        self.assertNotIn("maths.integers", content_text)
        self.assertNotIn("maths.ratio", content_text)

        # Total item count
        all_items = content.all_items()
        self.assertIn(str(len(all_items)), content_text)

        # Check computed class ranges for every subject
        from collections import defaultdict
        ranges = defaultdict(lambda: [999, -1])
        for it in all_items:
            ranges[it["subject"]][0] = min(ranges[it["subject"]][0], it["grade_min"])
            ranges[it["subject"]][1] = max(ranges[it["subject"]][1], it["grade_max"])
        for subj, r in ranges.items():
            subj_range = f"Classes {r[0]}–{r[1]}"
            self.assertIn(subj_range, content_text)

    def test_login_success_releases_ip_reservation_without_wiping_failures(self):
        """Successful login releases its per-IP reservation (decrements by 1) without wiping other failures."""
        ip = "198.51.100.42"
        c = make_csrf_client()

        # 1. 3 failed logins from this IP on different users
        for i in range(3):
            post_json(c, "/api/auth/login/", {"username": f"bad_u_{i}", "password": "wrong"}, REMOTE_ADDR=ip)

        ip_key_h = ratelimit.hash_key("login_ip", ip)
        rec = RateLimitRecord.objects.get(key_hash=ip_key_h, scope="login_ip")
        self.assertEqual(rec.failures, 3)

        # 2. 1 successful login from this IP
        r_ok = post_json(c, "/api/auth/login/", {
            "username": self.teacher.username,
            "password": self.teacher_password,
        }, REMOTE_ADDR=ip)
        self.assertEqual(r_ok.status_code, 200)

        # Per-IP record should have released its reservation: failures back to 3 (not 4, and not 0)
        rec.refresh_from_db()
        self.assertEqual(rec.failures, 3)

        # 3. 20 consecutive successful logins from the same IP must not lock out the IP
        school_ip = "198.51.100.99"
        for _ in range(20):
            c_school = make_csrf_client()
            r = post_json(c_school, "/api/auth/login/", {
                "username": self.teacher.username,
                "password": self.teacher_password,
            }, REMOTE_ADDR=school_ip)
            self.assertEqual(r.status_code, 200)

        # 21st login attempt should still be allowed (not 429)
        c_school2 = make_csrf_client()
        r21 = post_json(c_school2, "/api/auth/login/", {
            "username": self.teacher.username,
            "password": self.teacher_password,
        }, REMOTE_ADDR=school_ip)
        self.assertEqual(r21.status_code, 200)

    @override_settings(SITE_URL="http://testsite.com")
    def test_admin_teacher_management_and_reset_link(self):
        """Admin can add teacher with email and create reset links for ordinary teachers."""
        c = make_csrf_client()
        post_json(c, "/api/auth/login/", {"username": self.admin.username, "password": self.admin_password})

        # 1. Admin adds teacher
        r_add = post_json(c, "/api/admin/users/", {
            "username": "added_by_admin",
            "email": "added@example.com",
            "password": "ComplexPassword-123!",
        })
        self.assertEqual(r_add.status_code, 200)
        new_user = User.objects.get(username="added_by_admin")
        self.assertEqual(new_user.email, "added@example.com")

        # 2. Duplicate email rejected
        r_dup = post_json(c, "/api/admin/users/", {
            "username": "another_teacher",
            "email": "added@example.com",
            "password": "ComplexPassword-123!",
        })
        self.assertEqual(r_dup.status_code, 400)

        # 3. Create reset link for ordinary teacher
        r_link = post_json(c, f"/api/admin/users/{new_user.pk}/reset-link/")
        self.assertEqual(r_link.status_code, 200)
        self.assertIn("http://testsite.com/teacher/reset#", r_link.json()["link"])

        # 4. Cannot create reset link for admin or self
        r_link_admin = post_json(c, f"/api/admin/users/{self.admin.pk}/reset-link/")
        self.assertEqual(r_link_admin.status_code, 403)

    def test_password_validators(self):
        """Passwords must meet minimum length, numeric, common, and similarity checks."""
        c = make_csrf_client()
        post_json(c, "/api/auth/login/", {"username": self.admin.username, "password": self.admin_password})

        # Short password (< 8)
        r1 = post_json(c, "/api/admin/users/", {"username": "u1", "password": "123"})
        self.assertEqual(r1.status_code, 400)

        # Numeric password
        r2 = post_json(c, "/api/admin/users/", {"username": "u2", "password": "12345678"})
        self.assertEqual(r2.status_code, 400)

        # Common password
        r3 = post_json(c, "/api/admin/users/", {"username": "u3", "password": "password"})
        self.assertEqual(r3.status_code, 400)

        # Similar to username
        r4 = post_json(c, "/api/admin/users/", {"username": "teacherjane", "password": "teacherjane1"})
        self.assertEqual(r4.status_code, 400)

    def test_security_headers(self):
        """Security headers: Referrer-Policy, X-Frame-Options, CSP."""
        c = Client()
        response = c.get("/api/session/")
        self.assertEqual(response.headers.get("Referrer-Policy"), "same-origin")
        self.assertEqual(response.headers.get("X-Frame-Options"), "DENY")
        self.assertIn("Content-Security-Policy", response.headers)
        csp = response.headers["Content-Security-Policy"]
        self.assertIn("default-src 'self'", csp)

    def test_csrf_protection_enforced(self):
        """State-changing POST without CSRF token returns 403."""
        c = Client(enforce_csrf_checks=True)
        # Without GET /api/session/ or CSRF token
        r = c.post(
            "/api/auth/login/",
            json.dumps({"username": self.teacher.username, "password": self.teacher_password}),
            content_type="application/json",
        )
        self.assertEqual(r.status_code, 403)

    def test_student_data_export_and_delete(self):
        """Teachers and admins can export and delete students with name confirmation; demo cannot delete."""
        from learn.models import Classroom, Item, Learner, Response
        # Create test items and classroom for teacher
        item = Item.objects.create(
            key="export.test.1", subject="maths", topic="maths.add",
            grade_min=4, grade_max=4, difficulty=0.0,
            text_en="1 + 1?", options={"en": ["1", "2", "3", "4"]}, answer=1,
        )
        c1 = Classroom.objects.create(name="Class 4A", code="C4A100", teacher=self.teacher, grade=4)
        learner = Learner.objects.create(name="Aarav Sharma", grade=4, classroom=c1, subject="maths")
        Response.objects.create(learner=learner, item=item, lang="en", chosen=1, correct=True, phase="practice")

        # Other teacher
        other_teacher = User.objects.create_user("other_teacher", password="OtherPassword-123!")
        c2 = Classroom.objects.create(name="Class 4B", code="C4B200", teacher=other_teacher, grade=4)

        # 1. Teacher can export their student's data as JSON
        client_t = make_csrf_client()
        client_t.force_login(self.teacher)
        r_exp = client_t.get(f"/api/teacher/classes/{c1.code}/learners/{learner.pk}/export/")
        self.assertEqual(r_exp.status_code, 200)
        self.assertIn("attachment;", r_exp.headers.get("Content-Disposition", ""))
        exp_data = r_exp.json()
        self.assertEqual(exp_data["profile"]["name"], "Aarav Sharma")
        self.assertEqual(len(exp_data["answers"]), 1)
        self.assertEqual(exp_data["answers"][0]["item_key"], "export.test.1")

        # 2. Other teacher cannot export learner in c1
        client_other = make_csrf_client()
        client_other.force_login(other_teacher)
        r_other_exp = client_other.get(f"/api/teacher/classes/{c1.code}/learners/{learner.pk}/export/")
        self.assertEqual(r_other_exp.status_code, 404)

        # 3. Superadmin can export any student
        client_admin = make_csrf_client()
        client_admin.force_login(self.admin)
        r_admin_exp = client_admin.get(f"/api/admin/learners/{learner.pk}/export/")
        self.assertEqual(r_admin_exp.status_code, 200)

        # 4. Delete requires typing the learner name to confirm
        # Mismatched name fails with 400
        r_bad_name = post_json(client_t, f"/api/teacher/classes/{c1.code}/learners/{learner.pk}/delete/", {
            "confirm_name": "Wrong Name",
        })
        self.assertEqual(r_bad_name.status_code, 400)
        self.assertTrue(Learner.objects.filter(pk=learner.pk).exists())

        # Demo teacher cannot delete
        demo_u, _ = User.objects.get_or_create(username="demo_teacher")
        c_demo = Classroom.objects.create(name="Demo Class", code="DEMO99", teacher=demo_u, grade=4)
        demo_learner = Learner.objects.create(name="Demo Kid", grade=4, classroom=c_demo, subject="maths")
        client_demo = make_csrf_client()
        client_demo.force_login(demo_u)
        r_demo_del = post_json(client_demo, f"/api/teacher/classes/{c_demo.code}/learners/{demo_learner.pk}/delete/", {
            "confirm_name": "Demo Kid",
        })
        self.assertEqual(r_demo_del.status_code, 403)
        self.assertTrue(Learner.objects.filter(pk=demo_learner.pk).exists())

        # Admin delete with mismatched name returns 400
        r_admin_bad = post_json(client_admin, f"/api/admin/learners/{demo_learner.pk}/delete/", {
            "confirm_name": "Wrong Name",
        })
        self.assertEqual(r_admin_bad.status_code, 400)
        self.assertTrue(Learner.objects.filter(pk=demo_learner.pk).exists())

        # Admin delete with correct name succeeds
        r_admin_ok = post_json(client_admin, f"/api/admin/learners/{demo_learner.pk}/delete/", {
            "confirm_name": "Demo Kid",
        })
        self.assertEqual(r_admin_ok.status_code, 200)
        self.assertFalse(Learner.objects.filter(pk=demo_learner.pk).exists())

        # Teacher successfully deletes with correct name
        r_del_ok = post_json(client_t, f"/api/teacher/classes/{c1.code}/learners/{learner.pk}/delete/", {
            "confirm_name": "aarav sharma",
        })
        self.assertEqual(r_del_ok.status_code, 200)
        self.assertFalse(Learner.objects.filter(pk=learner.pk).exists())

    def test_health_check_endpoint(self):
        """GET /api/health/ returns 200 OK without requiring auth or cookies, and works with arbitrary Host."""
        c = Client()
        r = c.get("/api/health/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.content.decode("utf-8").strip(), "OK")
        self.assertNotIn("sessionid", r.cookies)
        self.assertNotIn("csrftoken", r.cookies)

        # Bypasses ALLOWED_HOSTS check
        r_disallowed = c.get("/api/health/", HTTP_HOST="disallowed-host.example.com")
        self.assertEqual(r_disallowed.status_code, 200)
        self.assertEqual(r_disallowed.content.decode("utf-8").strip(), "OK")

    def test_manifest_webmanifest_mime_type(self):
        """GET /manifest.webmanifest serves application/manifest+json."""
        c = Client()
        r = c.get("/manifest.webmanifest")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers.get("Content-Type"), "application/manifest+json")

    def test_student_pin_creation_and_duplicate_names(self):
        """Joining with class code requires 4-6 digit PIN; names must be unique within a class."""
        c = make_csrf_client()
        classroom = Classroom.objects.create(name="Class 5", code="CLS500", teacher=self.teacher, grade=5)

        # 1. Invalid PIN formats
        # Less than 4 digits
        r = post_json(c, "/api/learner/start/", {
            "name": "Rohan", "code": classroom.code, "pin": "123", "pin_confirm": "123"
        })
        self.assertEqual(r.status_code, 400)
        self.assertIn("PIN must be 4 to 6 digits", r.json()["error"])

        # Non-digits
        r = post_json(c, "/api/learner/start/", {
            "name": "Rohan", "code": classroom.code, "pin": "abcd", "pin_confirm": "abcd"
        })
        self.assertEqual(r.status_code, 400)
        self.assertIn("PIN must be 4 to 6 digits", r.json()["error"])

        # Mismatched PIN
        r = post_json(c, "/api/learner/start/", {
            "name": "Rohan", "code": classroom.code, "pin": "1234", "pin_confirm": "5678"
        })
        self.assertEqual(r.status_code, 400)
        self.assertIn("PINs do not match", r.json()["error"])

        # 2. Valid creation with PIN
        r_ok = post_json(c, "/api/learner/start/", {
            "name": "Rohan", "code": classroom.code, "pin": "1234", "pin_confirm": "1234"
        })
        self.assertEqual(r_ok.status_code, 200)
        rohan = Learner.objects.get(name="Rohan", classroom=classroom)
        self.assertTrue(bool(rohan.pin_hash))
        self.assertNotEqual(rohan.pin_hash, "1234")  # Stored hashed

        # 3. Duplicate name in class is rejected case-insensitively
        c2 = make_csrf_client()
        r_dup = post_json(c2, "/api/learner/start/", {
            "name": "rohan", "code": classroom.code, "pin": "9999", "pin_confirm": "9999"
        })
        self.assertEqual(r_dup.status_code, 400)
        self.assertIn("That name is already taken in this class", r_dup.json()["error"])

        # Practising without a class has no PIN and allows duplicate names across solo learners
        c3 = make_csrf_client()
        r_solo = post_json(c3, "/api/learner/start/", {"name": "Rohan", "grade": 5})
        self.assertEqual(r_solo.status_code, 200)
        solo_rohan = Learner.objects.get(pk=c3.session["learner_id"])
        self.assertIsNone(solo_rohan.classroom)
        self.assertIsNone(solo_rohan.pin_hash)

    def test_student_resume_and_3_tier_rate_limiting(self):
        """Resume with code, name and PIN. Rate limits: 5 per learner+IP, 5 per learner, 40 per IP."""
        c = make_csrf_client()
        classroom = Classroom.objects.create(name="Class 6", code="CLS600", teacher=self.teacher, grade=6)
        r_start = post_json(c, "/api/learner/start/", {
            "name": "Priya", "code": classroom.code, "pin": "4567", "pin_confirm": "4567"
        })
        self.assertEqual(r_start.status_code, 200)
        priya = Learner.objects.get(name="Priya", classroom=classroom)

        # 1. Generic error for wrong code, name or PIN
        client = make_csrf_client()
        r_wrong_code = post_json(client, "/api/learner/resume/", {
            "code": "BADCODE", "name": "Priya", "pin": "4567"
        })
        self.assertEqual(r_wrong_code.status_code, 400)
        self.assertEqual(r_wrong_code.json()["error"], "Wrong class code, student name, or PIN.")

        r_wrong_name = post_json(client, "/api/learner/resume/", {
            "code": classroom.code, "name": "WrongName", "pin": "4567"
        })
        self.assertEqual(r_wrong_name.status_code, 400)
        self.assertEqual(r_wrong_name.json()["error"], "Wrong class code, student name, or PIN.")

        r_wrong_pin = post_json(client, "/api/learner/resume/", {
            "code": classroom.code, "name": "Priya", "pin": "0000"
        })
        self.assertEqual(r_wrong_pin.status_code, 400)
        self.assertEqual(r_wrong_pin.json()["error"], "Wrong class code, student name, or PIN.")

        # 2. 5 wrong PINs per learner+IP locks out (6th attempt triggers 429)
        ip_test = "203.0.113.10"
        c_ip = make_csrf_client()
        for _ in range(5):
            r_wrong = post_json(c_ip, "/api/learner/resume/", {
                "code": classroom.code, "name": "Priya", "pin": "0000"
            }, REMOTE_ADDR=ip_test)
            self.assertEqual(r_wrong.status_code, 400)

        # 6th attempt locks out
        r_lock = post_json(c_ip, "/api/learner/resume/", {
            "code": classroom.code, "name": "Priya", "pin": "0000"
        }, REMOTE_ADDR=ip_test)
        self.assertEqual(r_lock.status_code, 429)

        # Correct PIN is blocked while locked
        r_correct_blocked = post_json(c_ip, "/api/learner/resume/", {
            "code": classroom.code, "name": "Priya", "pin": "4567"
        }, REMOTE_ADDR=ip_test)
        self.assertEqual(r_correct_blocked.status_code, 429)

        # 3. Teacher reset clears lockout
        c_teacher = make_csrf_client()
        c_teacher.force_login(self.teacher)
        r_reset = post_json(c_teacher, f"/api/teacher/classes/{classroom.code}/learners/{priya.pk}/pin/", {
            "pin": "5678"
        })
        self.assertEqual(r_reset.status_code, 200)

        # Now resume with new PIN succeeds from that IP
        r_resume_ok = post_json(c_ip, "/api/learner/resume/", {
            "code": classroom.code, "name": "Priya", "pin": "5678"
        }, REMOTE_ADDR=ip_test)
        self.assertEqual(r_resume_ok.status_code, 200)
        self.assertEqual(c_ip.session["learner_id"], priya.pk)

        # Session flush on leave
        r_leave = post_json(c_ip, "/api/learner/leave/")
        self.assertEqual(r_leave.status_code, 200)
        self.assertNotIn("learner_id", c_ip.session)

    def test_duplicate_names_candidate_search_and_dashboard_needs_pin(self):
        """Existing duplicate names in class match correct student by PIN; needs_pin prompt works."""
        from learn.models import Item
        Item.objects.get_or_create(
            key="test.maths.g4.1",
            defaults={
                "subject": "maths", "topic": "maths.add", "grade_min": 4, "grade_max": 4,
                "difficulty": 0.0, "text_en": "1+1", "options": {"en": ["1", "2"]}, "answer": 1,
            }
        )
        classroom = Classroom.objects.create(name="Class 4", code="CLS400", teacher=self.teacher, grade=4)
        from django.contrib.auth.hashers import make_password
        s1 = Learner.objects.create(name="Ananya", classroom=classroom, grade=4, pin_hash=make_password("1111"))
        s2 = Learner.objects.create(name="Ananya", classroom=classroom, grade=4, pin_hash=make_password("2222"))
        s3 = Learner.objects.create(name="Vijay", classroom=classroom, grade=4, pin_hash=None)

        # Resume s1 with PIN 1111
        c1 = make_csrf_client()
        r1 = post_json(c1, "/api/learner/resume/", {
            "code": classroom.code, "name": "Ananya", "pin": "1111"
        })
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(c1.session["learner_id"], s1.pk)

        # Resume s2 with PIN 2222
        c2 = make_csrf_client()
        r2 = post_json(c2, "/api/learner/resume/", {
            "code": classroom.code, "name": "Ananya", "pin": "2222"
        })
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(c2.session["learner_id"], s2.pk)

        # Student without PIN (s3): dashboard reports needs_pin = True
        c3 = make_csrf_client()
        session = c3.session
        session["learner_id"] = s3.pk
        session.save()
        r_dash = c3.get("/api/learner/dashboard/")
        self.assertEqual(r_dash.status_code, 200)
        self.assertTrue(r_dash.json()["needs_pin"])

        # s3 sets PIN via /api/learner/pin/
        r_set = post_json(c3, "/api/learner/pin/", {"pin": "3333", "pin_confirm": "3333"})
        self.assertEqual(r_set.status_code, 200)
        s3.refresh_from_db()
        self.assertTrue(bool(s3.pin_hash))

        # Dashboard now reports needs_pin = False
        r_dash2 = c3.get("/api/learner/dashboard/")
        self.assertEqual(r_dash2.status_code, 200)
        self.assertFalse(r_dash2.json()["needs_pin"])

    def test_admin_and_demo_pin_reset_permissions(self):
        """Admin can reset PIN, demo accounts cannot."""
        classroom = Classroom.objects.create(name="Class 9", code="CLS900", teacher=self.teacher, grade=9)
        from django.contrib.auth.hashers import make_password
        learner = Learner.objects.create(name="Kiran", classroom=classroom, grade=9, pin_hash=make_password("4444"))

        # Admin reset PIN succeeds
        c_admin = make_csrf_client()
        c_admin.force_login(self.admin)
        r_adm = post_json(c_admin, f"/api/admin/learners/{learner.pk}/pin/", {"pin": "9876"})
        self.assertEqual(r_adm.status_code, 200)

        # Demo teacher cannot reset PIN
        demo_t, _ = User.objects.get_or_create(username="demo_teacher")
        demo_class = Classroom.objects.create(name="Demo 9", code="DEMO09", teacher=demo_t, grade=9)
        demo_learner = Learner.objects.create(name="DemoKid", classroom=demo_class, grade=9)

        c_demot = make_csrf_client()
        c_demot.force_login(demo_t)
        r_demot = post_json(c_demot, f"/api/teacher/classes/{demo_class.code}/learners/{demo_learner.pk}/pin/", {
            "pin": "1234"
        })
        self.assertEqual(r_demot.status_code, 403)

        # Demo admin cannot reset PIN
        demo_t.is_superuser = True
        demo_t.save()
        c_demoadm = make_csrf_client()
        c_demoadm.force_login(demo_t)
        r_demoadm = post_json(c_demoadm, f"/api/admin/learners/{demo_learner.pk}/pin/", {"pin": "1234"})
        self.assertEqual(r_demoadm.status_code, 403)

    def test_pin_required_for_learner_start_and_join_with_class_code(self):
        """learner_start and learner_join require a valid confirmed PIN whenever a class code is used."""
        c = make_csrf_client()
        classroom = Classroom.objects.create(name="Class 3", code="CLS300", teacher=self.teacher, grade=3)

        # 1. learner_start with class code but no PIN
        r_no_pin = post_json(c, "/api/learner/start/", {
            "name": "Arun", "code": classroom.code,
        })
        self.assertEqual(r_no_pin.status_code, 400)
        self.assertIn("PIN must be 4 to 6 digits", r_no_pin.json()["error"])

        # 2. Solo student starts without class code -> succeeds without PIN
        c_solo = make_csrf_client()
        r_solo = post_json(c_solo, "/api/learner/start/", {
            "name": "Arun", "grade": 3,
        })
        self.assertEqual(r_solo.status_code, 200)

        # 3. Solo student joins class without PIN -> fails
        r_join_no_pin = post_json(c_solo, "/api/learner/join/", {
            "code": classroom.code,
        })
        self.assertEqual(r_join_no_pin.status_code, 400)
        self.assertIn("PIN must be 4 to 6 digits", r_join_no_pin.json()["error"])

        # 4. Solo student joins class with PIN -> succeeds
        r_join_ok = post_json(c_solo, "/api/learner/join/", {
            "code": classroom.code, "pin": "5555", "pin_confirm": "5555",
        })
        self.assertEqual(r_join_ok.status_code, 200)
        arun = Learner.objects.get(name="Arun", classroom=classroom)
        self.assertTrue(bool(arun.pin_hash))

    def test_learner_set_pin_guards_existing_pin_and_solo_learner(self):
        """learner_set_pin returns 403 if learner already has a PIN or does not belong to a class."""
        classroom = Classroom.objects.create(name="Class 2", code="CLS200", teacher=self.teacher, grade=2)
        from django.contrib.auth.hashers import make_password
        has_pin = Learner.objects.create(name="HasPin", classroom=classroom, grade=2, pin_hash=make_password("1234"))
        solo = Learner.objects.create(name="SoloKid", classroom=None, grade=2, pin_hash=None)

        # 1. Learner who already has a PIN cannot overwrite it via /api/learner/pin/
        c1 = make_csrf_client()
        s1 = c1.session
        s1["learner_id"] = has_pin.pk
        s1.save()
        r1 = post_json(c1, "/api/learner/pin/", {"pin": "9999", "pin_confirm": "9999"})
        self.assertEqual(r1.status_code, 403)

        # 2. Solo learner cannot set a PIN
        c2 = make_csrf_client()
        s2 = c2.session
        s2["learner_id"] = solo.pk
        s2.save()
        r2 = post_json(c2, "/api/learner/pin/", {"pin": "9999", "pin_confirm": "9999"})
        self.assertEqual(r2.status_code, 403)

    def test_learner_resume_rate_limits_nonexistent_and_dummy_password(self):
        """Unknown names/codes lock out after 5 attempts from an IP, exactly like existing learners."""
        c = make_csrf_client()
        test_ip = "198.51.100.22"

        # 5 wrong attempts for a non-existent name
        for _ in range(5):
            r = post_json(c, "/api/learner/resume/", {
                "code": "NONEXIST", "name": "FakeStudent", "pin": "0000"
            }, REMOTE_ADDR=test_ip)
            self.assertEqual(r.status_code, 400)
            self.assertEqual(r.json()["error"], "Wrong class code, student name, or PIN.")

        # 6th attempt locks out with 429
        r_lock = post_json(c, "/api/learner/resume/", {
            "code": "NONEXIST", "name": "FakeStudent", "pin": "0000"
        }, REMOTE_ADDR=test_ip)
        self.assertEqual(r_lock.status_code, 429)

    def test_learner_leave_preserves_teacher_session(self):
        """learner_leave removes learner_id and cycles session key, without flushing teacher login."""
        c = make_csrf_client()
        c.force_login(self.teacher)
        learner = Learner.objects.create(name="StudentX", grade=4)
        s = c.session
        s["learner_id"] = learner.pk
        s.save()

        # Both teacher and student are active in the session
        self.assertIn("_auth_user_id", c.session)
        self.assertEqual(c.session["learner_id"], learner.pk)

        r = post_json(c, "/api/learner/leave/")
        self.assertEqual(r.status_code, 200)

        # Learner is removed, teacher session is preserved
        self.assertNotIn("learner_id", c.session)
        self.assertIn("_auth_user_id", c.session)
        self.assertEqual(int(c.session["_auth_user_id"]), self.teacher.pk)

    def test_learner_admin_excludes_pin_hash(self):
        """learn/admin.py excludes pin_hash from Django admin."""
        from django.contrib import admin
        from learn.models import Learner
        model_admin = admin.site._registry.get(Learner)
        self.assertIsNotNone(model_admin)
        self.assertIn("pin_hash", model_admin.exclude or ())
