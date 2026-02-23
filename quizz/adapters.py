import os

import requests
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.core.files.base import ContentFile
from django.contrib.auth import get_user_model


User = get_user_model()


class CustomSocialAccountAdapter(DefaultSocialAccountAdapter):
    def _build_unique_username(self, base_username: str) -> str:
        base = (base_username or "user").strip().lower().replace(" ", "")
        base = "".join(ch for ch in base if ch.isalnum() or ch in "._-")
        if not base:
            base = "user"

        username = base
        counter = 1
        while User.objects.filter(username=username).exists():
            username = f"{base}{counter}"
            counter += 1
        return username

    def populate_user(self, request, sociallogin, data):
        user = super().populate_user(request, sociallogin, data)

        email = (data.get("email") or sociallogin.account.extra_data.get("email") or "").strip().lower()
        if email:
            local_part = email.split("@")[0]
            user.username = self._build_unique_username(local_part)
            user.email = email
        elif not user.username:
            user.username = self._build_unique_username("user")

        return user

    def save_user(self, request, sociallogin, form=None):
        user = super().save_user(request, sociallogin, form)

        picture_url = sociallogin.account.extra_data.get("picture")
        if picture_url and not user.profile_photo:
            try:
                resp = requests.get(picture_url, timeout=5)
                if resp.status_code == 200 and resp.content:
                    filename = f"google_{user.username}.jpg"
                    user.profile_photo.save(filename, ContentFile(resp.content), save=True)
            except Exception:
                # Photo is optional; keep signup flow resilient.
                pass

        return user
