"""Security headers, health check, and response protection middleware."""
from django.db import connection
from django.http import HttpResponse


class HealthCheckMiddleware:
    """Intercepts /api/health/ before Django's SecurityMiddleware host validation
    so that Docker, Render, and container monitoring probes succeed even when 127.0.0.1
    or internal container IPs are not listed in ALLOWED_HOSTS.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path_info == "/api/health/":
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    cursor.fetchone()
                return HttpResponse("OK", content_type="text/plain; charset=utf-8", status=200)
            except Exception:
                return HttpResponse("Service Unavailable", content_type="text/plain; charset=utf-8", status=503)
        return self.get_response(request)


class SecurityHeadersMiddleware:
    """Sets Content-Security-Policy and additional defense-in-depth headers."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        # Allow app's own files, Google Fonts, inline styles (for styling & React attributes),
        # audio from self and blob URLs, and images/data-uris.
        # Ensure Django admin and React SPA function seamlessly without unsafe-inline scripts.
        csp = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "img-src 'self' data:; "
            "media-src 'self' blob:; "
            "connect-src 'self'; "
            "manifest-src 'self'; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "form-action 'self'; "
            "frame-ancestors 'none';"
        )
        response.headers.setdefault("Content-Security-Policy", csp)
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault("X-Frame-Options", "DENY")
        return response
