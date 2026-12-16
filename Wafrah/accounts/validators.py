from django.core.exceptions import ValidationError

MAX_UPLOAD_SIZE = 5 * 1024 * 1024  # 5 MB


def validate_max_5mb(file):
    if file.size > MAX_UPLOAD_SIZE:
        raise ValidationError("حجم الملف يجب ألا يتجاوز 5 ميجابايت.")