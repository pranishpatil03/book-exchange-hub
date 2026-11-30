from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Profile
from .validators import validate_avatar

User = get_user_model()


class StyledFormMixin:
    """Gives every text-like widget the .input class for the shared stylesheet."""

    def style_fields(self):
        for field in self.fields.values():
            if not isinstance(field.widget, (forms.CheckboxInput, forms.FileInput)):
                field.widget.attrs.setdefault("class", "input")


def avatar_widget():
    accept = ",".join(f".{e}" for e in settings.AVATAR_ALLOWED_EXTENSIONS)
    return forms.FileInput(attrs={"accept": accept, "data-max-mb": settings.AVATAR_MAX_MB, "data-avatar": "1"})


class LoginForm(StyledFormMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style_fields()


class SignupForm(StyledFormMixin, UserCreationForm):
    email = forms.EmailField(help_text="Used for account recovery only. Never shown to others.")
    unit = forms.CharField(label="Block / room", max_length=30, required=False)
    avatar = forms.ImageField(
        required=False,
        validators=[validate_avatar],
        widget=avatar_widget(),
        help_text=f"JPG, PNG or WEBP, up to {settings.AVATAR_MAX_MB} MB.",
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style_fields()
        self.fields["email"].widget.attrs.update({"autocomplete": "email"})

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            profile = user.profile
            profile.unit = self.cleaned_data.get("unit", "")
            if self.cleaned_data.get("avatar"):
                profile.avatar = self.cleaned_data["avatar"]
            profile.save()
        return user


class UserUpdateForm(StyledFormMixin, forms.ModelForm):
    email = forms.EmailField()

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style_fields()

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Another account already uses this email.")
        return email


class ProfileForm(StyledFormMixin, forms.ModelForm):
    remove_avatar = forms.BooleanField(required=False, label="Remove my current photo")

    class Meta:
        model = Profile
        fields = ("avatar", "unit", "bio")
        widgets = {"avatar": avatar_widget(), "bio": forms.Textarea(attrs={"rows": 3})}
        help_texts = {"avatar": f"JPG, PNG or WEBP, up to {settings.AVATAR_MAX_MB} MB."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style_fields()

    def save(self, commit=True):
        profile = super().save(commit=False)
        if self.cleaned_data.get("remove_avatar") and "avatar" not in self.changed_data:
            profile.avatar = None
        if commit:
            profile.save()
        return profile
