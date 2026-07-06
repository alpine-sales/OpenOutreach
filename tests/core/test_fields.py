# tests/core/test_fields.py
"""EncryptedCharField / EncryptedJSONField: transparent at the ORM boundary,
ciphertext at rest — see openoutreach/core/fields.py."""
from django.db import connection

import pytest

from openoutreach.core.models import SiteConfig
from openoutreach.linkedin.models import LinkedInProfile
from tests.factories import UserFactory


@pytest.mark.django_db
class TestEncryptedCharField:
    def test_round_trips_through_the_orm(self):
        cfg = SiteConfig.load()
        cfg.llm_api_key = "sk-super-secret"
        cfg.save()
        cfg.refresh_from_db()
        assert cfg.llm_api_key == "sk-super-secret"

    def test_ciphertext_at_rest(self):
        cfg = SiteConfig.load()
        cfg.llm_api_key = "sk-super-secret"
        cfg.save()
        with connection.cursor() as cursor:
            cursor.execute("SELECT llm_api_key FROM core_siteconfig WHERE id = %s", [cfg.pk])
            raw = cursor.fetchone()[0]
        assert raw != "sk-super-secret"
        assert "sk-super-secret" not in raw

    def test_empty_string_passes_through_unencrypted(self):
        cfg = SiteConfig.load()
        cfg.llm_api_key = ""
        cfg.save()
        with connection.cursor() as cursor:
            cursor.execute("SELECT llm_api_key FROM core_siteconfig WHERE id = %s", [cfg.pk])
            raw = cursor.fetchone()[0]
        assert raw == ""


@pytest.mark.django_db
class TestEncryptedJSONField:
    def test_round_trips_a_dict_through_the_orm(self):
        profile = LinkedInProfile.objects.create(
            user=UserFactory(), linkedin_username="u", linkedin_password="pw",
        )
        profile.cookie_data = {"cookies": [{"name": "li_at", "value": "abc123"}]}
        profile.save()
        profile.refresh_from_db()
        assert profile.cookie_data == {"cookies": [{"name": "li_at", "value": "abc123"}]}

    def test_ciphertext_at_rest(self):
        profile = LinkedInProfile.objects.create(
            user=UserFactory(), linkedin_username="u", linkedin_password="pw",
        )
        profile.cookie_data = {"cookies": [{"name": "li_at", "value": "abc123"}]}
        profile.save()
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT cookie_data FROM linkedin_linkedinprofile WHERE id = %s", [profile.pk],
            )
            raw = cursor.fetchone()[0]
        assert "abc123" not in raw
        assert "li_at" not in raw

    def test_none_passes_through(self):
        profile = LinkedInProfile.objects.create(
            user=UserFactory(), linkedin_username="u", linkedin_password="pw",
        )
        assert profile.cookie_data is None
        profile.refresh_from_db()
        assert profile.cookie_data is None
