from django.conf import settings
from django.core.files.storage import FileSystemStorage


def private_storage():
    """تخزين خاص خارج الروابط العامة (ملفات الإثبات والفواتير)."""
    return FileSystemStorage(location=settings.PRIVATE_ROOT)