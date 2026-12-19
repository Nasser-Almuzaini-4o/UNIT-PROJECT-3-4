import base64
import io
import json
import logging

import requests
from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image, ImageOps

from .models import Asset

logger = logging.getLogger(__name__)

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
GEMINI_TIMEOUT = 30
IMAGE_TIMEOUT = 10
MAX_IMAGES = 4
IMAGE_SIZE = 1024  # أكبر بُعد للصورة المرسلة

MSG_NOT_CONFIGURED = "خدمة الذكاء الاصطناعي غير مهيأة. أضف مفتاح Gemini واسم النموذج في ملف .env."
MSG_FAILED = "تعذر تحليل الصور الآن، حاول لاحقاً."
MSG_NO_IMAGES = "اختر صورة واحدة على الأقل للأصل قبل طلب الاقتراح."
MSG_BAD_RESULT = "لم نحصل على نتيجة صالحة من التحليل، حاول مرة أخرى."

CONDITIONS = Asset.Condition.values  # new, like_new, good, fair, needs_repair

RESPONSE_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "condition": {"type": "STRING", "enum": CONDITIONS},
        "depreciation_percent": {"type": "INTEGER"},
        "reasons": {"type": "STRING"},
    },
    "required": ["condition", "depreciation_percent", "reasons"],
}


def is_configured():
    return bool(settings.GEMINI_API_KEY and settings.GEMINI_MODEL)


def _jpeg_part(raw_bytes):
    """يصغّر الصورة إلى 1024px ويحوّلها JPEG، ويرجعها بصيغة Gemini (base64)."""
    with Image.open(io.BytesIO(raw_bytes)) as img:
        img = ImageOps.exif_transpose(img).convert("RGB")
        img.thumbnail((IMAGE_SIZE, IMAGE_SIZE))
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=85)
    return {
        "inline_data": {
            "mime_type": "image/jpeg",
            "data": base64.b64encode(buffer.getvalue()).decode("ascii"),
        }
    }


def parts_from_uploads(files):
    """الصور المختارة في الفورم (قبل الحفظ)."""
    parts = []
    for file in list(files)[:MAX_IMAGES]:
        try:
            file.seek(0)
            parts.append(_jpeg_part(file.read()))
        except (OSError, ValueError):
            logger.warning("Skipped unreadable upload %s", getattr(file, "name", ""))
        finally:
            file.seek(0)
    return parts


def parts_from_asset(asset):
    """الصور المحفوظة للأصل في Cloudinary (نسخة مصغّرة)."""
    parts = []
    for image in asset.assetimage_set.order_by("order", "pk")[:MAX_IMAGES]:
        url = image.image.build_url(
            secure=True, width=IMAGE_SIZE, height=IMAGE_SIZE, crop="limit", format="jpg"
        )
        try:
            response = requests.get(url, timeout=IMAGE_TIMEOUT)
            response.raise_for_status()
            parts.append(_jpeg_part(response.content))
        except (requests.RequestException, OSError, ValueError) as error:
            logger.error("Image download failed %s: %s", url, error)
    return parts


def build_prompt(title, category, description):
    return (
        "You are an expert appraiser of used institutional assets (furniture, office "
        "equipment, electronics, vehicles, machinery).\n"
        "Look at the photos above and estimate the asset's physical condition and depreciation.\n\n"
        f"Asset title: {title or '-'}\n"
        f"Category: {category or '-'}\n"
        f"Description: {description or '-'}\n\n"
        f"condition must be exactly one of: {', '.join(CONDITIONS)}\n"
        "  new = unused | like_new = barely used, no visible wear | good = normal light wear\n"
        "  fair = clear wear but works | needs_repair = damaged or needs fixing\n"
        "depreciation_percent: integer 0-100, the estimated share of value lost compared "
        "with a new identical item, based on visible wear and apparent age.\n"
        "reasons: 1-3 short sentences in Arabic describing what you saw in the photos.\n"
        "Base your answer only on what is visible. If photos are unclear, say so in reasons "
        "and stay conservative.\n"
        "Answer with JSON only."
    )


def parse_result(data):
    """يتحقق من رد Gemini ويرجع القيم نظيفة، أو يرمي ValidationError."""
    try:
        parts = data["candidates"][0]["content"]["parts"]
        text = "".join(part.get("text", "") for part in parts if not part.get("thought"))
        result = json.loads(text)
        condition = result["condition"]
        depreciation = int(result["depreciation_percent"])
        reasons = str(result.get("reasons", "")).strip()[:500]
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        raise ValidationError(MSG_BAD_RESULT)

    if condition not in CONDITIONS or not 0 <= depreciation <= 100:
        raise ValidationError(MSG_BAD_RESULT)
    return {"condition": condition, "depreciation_percent": depreciation, "reasons": reasons}


def suggest_condition(image_parts, title="", category="", description=""):
    """يرسل الصور لـ Gemini ويرجع الاقتراح. لا يحفظ شيئاً."""
    if not is_configured():
        raise ValidationError(MSG_NOT_CONFIGURED)
    if not image_parts:
        raise ValidationError(MSG_NO_IMAGES)

    payload = {
        "contents": [{
            "role": "user",
            "parts": [*image_parts, {"text": build_prompt(title, category, description)}],
        }],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 2048,
            "responseMimeType": "application/json",
            "responseSchema": RESPONSE_SCHEMA,
        },
    }
    try:
        response = requests.post(
            GEMINI_URL.format(model=settings.GEMINI_MODEL),
            headers={
                "x-goog-api-key": settings.GEMINI_API_KEY,
                "content-type": "application/json",
            },
            json=payload,
            timeout=GEMINI_TIMEOUT,
        )
    except requests.RequestException as error:
        logger.error("Gemini request failed: %s", error)
        raise ValidationError(MSG_FAILED)

    if response.status_code != 200:
        logger.error("Gemini error %s: %s", response.status_code, response.text[:300])
        raise ValidationError(MSG_FAILED)

    try:
        data = response.json()
    except ValueError:
        raise ValidationError(MSG_BAD_RESULT)
    return parse_result(data)