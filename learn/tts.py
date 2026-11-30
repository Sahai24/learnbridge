import hashlib
import time
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.core.cache import cache
from django.http import Http404, HttpResponse, JsonResponse
from django.views.decorators.http import require_http_methods

from .views import _learner

RATE_LIMIT_FETCHES = 120
RATE_LIMIT_WINDOW_SECS = 600  # 10 minutes
CACHE_DURATION_SECS = 86400  # 1 day
MAX_AUDIO_BYTES = 1024 * 1024  # 1 MB


@require_http_methods(["GET"])
def tts(request):
    if not getattr(settings, "ONLINE_TTS", True):
        raise Http404("Online TTS is disabled.")

    learner = _learner(request)
    if not learner and not request.user.is_authenticated:
        return JsonResponse({"error": "Sign in required."}, status=401)

    lang = request.GET.get("lang", "").strip()
    text = request.GET.get("text", "").strip()

    if lang not in ("en", "hi", "kn"):
        return JsonResponse({"error": "Invalid language."}, status=400)

    if not (1 <= len(text) <= 200):
        return JsonResponse({"error": "Text must be between 1 and 200 characters."}, status=400)

    cache_key = f"tts:{hashlib.sha256(f'{lang}:{text}'.encode('utf-8')).hexdigest()}"
    cached = cache.get(cache_key)
    if cached is not None:
        resp = HttpResponse(cached, content_type="audio/mpeg")
        resp["Cache-Control"] = "private, max-age=86400"
        return resp

    # Rate limiting on uncached fetches per session
    session_key = request.session.session_key
    if not session_key:
        request.session.save()
        session_key = request.session.session_key

    rate_key = f"tts_rate:{session_key}"
    now = time.time()
    history = cache.get(rate_key, [])
    history = [t for t in history if now - t < RATE_LIMIT_WINDOW_SECS]
    if len(history) >= RATE_LIMIT_FETCHES:
        return JsonResponse({"error": "Rate limit reached. Please wait a moment."}, status=429)

    # Count every upstream attempt toward the rate limit
    history.append(now)
    cache.set(rate_key, history, timeout=RATE_LIMIT_WINDOW_SECS)

    params = urllib.parse.urlencode({
        "ie": "UTF-8",
        "client": "tw-ob",
        "tl": lang,
        "q": text,
        "textlen": str(len(text)),
    })
    url = f"https://translate.google.com/translate_tts?{params}"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    )

    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            if resp.status != 200:
                return JsonResponse({"error": "Upstream speech error."}, status=502)

            content_type = resp.headers.get("Content-Type", "")
            if not content_type.startswith("audio/"):
                return JsonResponse({"error": "Upstream did not return audio."}, status=502)

            data = resp.read(MAX_AUDIO_BYTES + 1)
            if len(data) > MAX_AUDIO_BYTES:
                return JsonResponse({"error": "Audio response too large."}, status=502)
    except (urllib.error.URLError, TimeoutError, OSError):
        return JsonResponse({"error": "Speech audio service unavailable."}, status=502)

    cache.set(cache_key, data, timeout=CACHE_DURATION_SECS)

    audio_resp = HttpResponse(data, content_type="audio/mpeg")
    audio_resp["Cache-Control"] = "private, max-age=86400"
    return audio_resp
