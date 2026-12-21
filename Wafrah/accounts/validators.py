import re

from django.core.exceptions import ValidationError

MAX_UPLOAD_SIZE = 5 * 1024 * 1024  # 5 MB

_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")

def validate_max_5mb(file):

    if getattr(file, "_committed", False):
        return
    try:
        size = file.size
    except (OSError, ValueError):
        return
    if size > MAX_UPLOAD_SIZE:
        raise ValidationError("حجم الملف يجب ألا يتجاوز 5 ميجابايت.")

def to_ascii_digits(value):
    return (value or "").translate(_DIGITS)


def normalize_cr_number(value):
    return re.sub(r"[\s-]", "", to_ascii_digits(value))


def validate_cr_number(value):
    if not re.fullmatch(r"70\d{8}", value or ""):
        raise ValidationError("رقم السجل التجاري يجب أن يكون 10 أرقام ويبدأ بـ 70.")


def normalize_phone(value):

    phone = re.sub(r"[\s\-()]", "", to_ascii_digits(value))
    for prefix in ("+966", "00966", "966"):
        if phone.startswith(prefix):
            phone = "0" + phone[len(prefix):]
            break
    if re.fullmatch(r"5\d{8}", phone):
        phone = "0" + phone
    if not re.fullmatch(r"05\d{8}", phone):
        raise ValidationError("أدخل رقم جوال سعودي صحيح مثل 05XXXXXXXX.")
    return phone


def phone_variants(phone):
   
    local = phone[1:]  # 5XXXXXXXX
    return [phone, local, "+966" + local, "966" + local, "00966" + local]