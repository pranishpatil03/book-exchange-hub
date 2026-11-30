import os

from django.conf import settings
from django.core.exceptions import ValidationError


def validate_avatar(file):
    """Allow only JPG/PNG/WEBP files up to AVATAR_MAX_MB."""
    ext = os.path.splitext(file.name)[1].lower().lstrip(".")
    allowed = settings.AVATAR_ALLOWED_EXTENSIONS
    if ext not in allowed:
        raise ValidationError(
            "Unsupported file type '.%(ext)s'. Use %(allowed)s.",
            params={"ext": ext or "none", "allowed": ", ".join(a.upper() for a in allowed)},
            code="bad_extension",
        )
    limit = settings.AVATAR_MAX_MB * 1024 * 1024
    if file.size > limit:
        raise ValidationError(
            "Image is %(size).1f MB. The maximum is %(max)d MB.",
            params={"size": file.size / 1024 / 1024, "max": settings.AVATAR_MAX_MB},
            code="too_large",
        )
