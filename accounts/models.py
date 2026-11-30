import uuid

from django.conf import settings
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver

from .validators import validate_avatar


def avatar_path(instance, filename):
    """Store avatars under a random name so uploads never collide or leak names."""
    ext = filename.rsplit(".", 1)[-1].lower()
    return f"avatars/{instance.user_id}_{uuid.uuid4().hex[:10]}.{ext}"


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    avatar = models.ImageField(upload_to=avatar_path, blank=True, validators=[validate_avatar])
    unit = models.CharField("Block / room", max_length=30, blank=True)
    bio = models.TextField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Profile of {self.user.username}"

    @property
    def initial(self):
        return (self.user.username[:1] or "?").upper()

    def save(self, *args, **kwargs):
        # Replacing or removing an avatar deletes the old file from disk.
        if self.pk:
            old = Profile.objects.filter(pk=self.pk).only("avatar").first()
            if old and old.avatar and old.avatar.name != self.avatar.name:
                old.avatar.delete(save=False)
        super().save(*args, **kwargs)


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.get_or_create(user=instance)
