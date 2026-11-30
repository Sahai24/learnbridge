"""Database-backed rate limiting and brute force protection."""
import hashlib
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.utils import timezone

from .models import RateLimitRecord


def get_client_ip(request):
    """Resolve client IP safely. Never trust X-Forwarded-For unless TRUSTED_PROXY=1.
    When TRUSTED_PROXY=1, take the LAST entry appended by the trusted reverse proxy.
    """
    if getattr(settings, "TRUSTED_PROXY", False):
        xff = request.META.get("HTTP_X_FORWARDED_FOR")
        if xff:
            parts = [p.strip() for p in xff.split(",") if p.strip()]
            if parts:
                return parts[-1]
    return request.META.get("REMOTE_ADDR") or "127.0.0.1"


def hash_key(scope, identifier):
    """Hash rate limit key to avoid storing raw IPs, usernames or secrets."""
    return hashlib.sha256(f"{scope}:{identifier}".encode("utf-8")).hexdigest()


def hash_account(username):
    if not username:
        return ""
    return hashlib.sha256(f"account:{str(username).lower().strip()}".encode("utf-8")).hexdigest()


def purge_old_records():
    """Remove expired and stale rate limit records."""
    now = timezone.now()
    stale_threshold = now - timedelta(hours=2)
    RateLimitRecord.objects.filter(
        updated__lt=stale_threshold,
        locked_until__isnull=True,
    ).delete()
    RateLimitRecord.objects.filter(
        locked_until__lt=now - timedelta(minutes=30),
    ).delete()


def _get_or_create_locked(key_h, scope, defaults):
    """Get or create RateLimitRecord with row locking inside an active transaction,
    handling concurrency IntegrityError.
    """
    rec = RateLimitRecord.objects.select_for_update().filter(key_hash=key_h, scope=scope).first()
    if rec:
        return rec, False
    try:
        with transaction.atomic():
            return RateLimitRecord.objects.create(
                key_hash=key_h,
                scope=scope,
                **defaults,
            ), True
    except IntegrityError:
        return RateLimitRecord.objects.select_for_update().filter(key_hash=key_h, scope=scope).first(), False


def is_rate_limited(scope, identifier):
    """Check if scope:identifier is currently locked out.
    Returns (is_locked, retry_after_seconds).
    """
    key_h = hash_key(scope, identifier)
    now = timezone.now()
    record = RateLimitRecord.objects.filter(key_hash=key_h, scope=scope).first()
    if record and record.locked_until and record.locked_until > now:
        retry_after = max(1, int((record.locked_until - now).total_seconds()))
        return True, retry_after
    return False, 0


def record_failure(scope, identifier, max_failures=5, lock_duration_sec=900, account=None):
    """Record an action failure within a time window of lock_duration_sec from the first failure.
    Lock, check, increment and save happen in one contiguous transaction.
    """
    key_h = hash_key(scope, identifier)
    acct_h = hash_account(account) if account else ""
    now = timezone.now()

    try:
        purge_old_records()
    except Exception:
        pass

    with transaction.atomic():
        record, created = _get_or_create_locked(
            key_h,
            scope,
            defaults={"failures": 0, "first_failure": now, "account_hash": acct_h},
        )
        if acct_h and not record.account_hash:
            record.account_hash = acct_h

        # 1. Active lock: keep existing lock
        if record.locked_until and record.locked_until > now:
            return

        # 2. Lock has expired: start again
        if record.locked_until and record.locked_until <= now:
            record.failures = 1
            record.first_failure = now
            record.locked_until = None
            record.save()
            return

        # 3. Window expired: start again
        if record.first_failure and (now - record.first_failure).total_seconds() > lock_duration_sec:
            record.failures = 1
            record.first_failure = now
            record.locked_until = None
            record.save()
            return

        # 4. Within window: increment failures
        if not record.first_failure or record.failures == 0:
            record.first_failure = now
        record.failures += 1
        if record.failures >= max_failures:
            record.locked_until = now + timedelta(seconds=lock_duration_sec)
        record.save()


def reserve_attempt(scope, identifier, max_failures=5, lock_duration_sec=900, account=None):
    """Atomically reserve a login/auth attempt before authentication.
    Lock, check, increment and save happen in one contiguous transaction.
    Returns (is_allowed, retry_after_seconds).
    If allowed, the attempt is already counted; release with release_reservation on success.
    """
    key_h = hash_key(scope, identifier)
    acct_h = hash_account(account) if account else ""
    now = timezone.now()

    try:
        purge_old_records()
    except Exception:
        pass

    with transaction.atomic():
        record, created = _get_or_create_locked(
            key_h,
            scope,
            defaults={"failures": 0, "first_failure": now, "account_hash": acct_h},
        )
        if acct_h and not record.account_hash:
            record.account_hash = acct_h

        # 1. Currently locked
        if record.locked_until and record.locked_until > now:
            retry_after = max(1, int((record.locked_until - now).total_seconds()))
            return False, retry_after

        # 2. Lock has expired: reset failures
        if record.locked_until and record.locked_until <= now:
            record.failures = 0
            record.first_failure = now
            record.locked_until = None

        # 3. Window expired: reset failures
        if record.first_failure and (now - record.first_failure).total_seconds() > lock_duration_sec:
            record.failures = 0
            record.first_failure = now
            record.locked_until = None

        # 4. Already at threshold: lock out
        if record.failures >= max_failures:
            record.locked_until = now + timedelta(seconds=lock_duration_sec)
            record.save()
            return False, lock_duration_sec

        # 5. Reserve attempt
        if not record.first_failure or record.failures == 0:
            record.first_failure = now
        record.failures += 1
        if record.failures >= max_failures:
            record.locked_until = now + timedelta(seconds=lock_duration_sec)
        record.save()
        return True, 0


def release_reservation(scope, identifier):
    """Release a reserved attempt upon success.
    Decrements failures by 1 and removes a lock caused by that attempt,
    without wiping other failures.
    """
    key_h = hash_key(scope, identifier)
    with transaction.atomic():
        record = (
            RateLimitRecord.objects.select_for_update()
            .filter(key_hash=key_h, scope=scope)
            .first()
        )
        if not record or record.failures <= 0:
            return
        record.failures -= 1
        record.locked_until = None
        if record.failures == 0:
            record.first_failure = None
        record.save()


def clear_failures(scope, identifier):
    """Clear failures for a specific identifier upon success."""
    key_h = hash_key(scope, identifier)
    RateLimitRecord.objects.filter(key_hash=key_h, scope=scope).delete()


def clear_account_lockout(username):
    """Clear all lockout and failure records associated with an account."""
    if not username:
        return
    acct_h = hash_account(username)
    RateLimitRecord.objects.filter(account_hash=acct_h).delete()


def rate_limit_response(retry_after, message=None):
    """Standardized HTTP 429 response with Retry-After header."""
    msg = message or "Too many attempts. Please try again later."
    response = JsonResponse({"error": msg}, status=429)
    response["Retry-After"] = str(retry_after)
    return response
