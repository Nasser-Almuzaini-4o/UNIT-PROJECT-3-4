from urllib.parse import urlparse

from django.core.exceptions import ValidationError

# روابط خرائط قوقل المقبولة (رابط «مشاركة» المختصر أو الرابط الكامل)
SHORT_HOSTS = {"maps.app.goo.gl"}
MAPS_HOSTS = {"maps.google.com"}


def validate_google_maps_url(value):
    """يقبل روابط خرائط قوقل فقط، مثل:
    https://maps.app.goo.gl/xxxx أو https://www.google.com/maps/... أو https://goo.gl/maps/xxxx"""
    parsed = urlparse(value or "")
    host = (parsed.hostname or "").lower()
    path = parsed.path or ""

    is_short = host in SHORT_HOSTS
    is_goo_gl = host == "goo.gl" and path.startswith("/maps")
    is_maps_host = host in MAPS_HOSTS
    # google.com أو google.com.sa وغيرها، والمسار يبدأ بـ /maps
    bare = host[4:] if host.startswith("www.") else host
    is_google_maps = bare.startswith("google.") and path.startswith("/maps")

    if parsed.scheme not in ("http", "https") or not (is_short or is_goo_gl or is_maps_host or is_google_maps):
        raise ValidationError("أدخل رابط موقع من خرائط قوقل (من زر «مشاركة» ثم «نسخ الرابط»).")