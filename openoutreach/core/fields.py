# openoutreach/core/fields.py
"""Transparent at-rest encryption for credential fields (Fernet, key derived
from SECRET_KEY). Empty/None values pass through unencrypted so blank=True
defaults and truthiness checks (e.g. bettercontact.py:is_configured()) keep
working unchanged."""
from __future__ import annotations

import base64
import json

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from django.conf import settings
from django.db import models

_HKDF_SALT = b"openoutreach-field-encryption"
_fernet_cache: Fernet | None = None


def _fernet() -> Fernet:
    global _fernet_cache
    if _fernet_cache is None:
        key = HKDF(
            algorithm=hashes.SHA256(), length=32, salt=_HKDF_SALT, info=b"",
        ).derive(settings.SECRET_KEY.encode())
        _fernet_cache = Fernet(base64.urlsafe_b64encode(key))
    return _fernet_cache


def encrypt_str(value: str) -> str:
    """Encrypt a plaintext string; empty string passes through unchanged."""
    if not value:
        return value
    return _fernet().encrypt(value.encode()).decode()


def decrypt_str(value: str) -> str:
    """Decrypt a stored string; empty string passes through unchanged."""
    if not value:
        return value
    return _fernet().decrypt(value.encode()).decode()


class EncryptedCharField(models.CharField):
    """A CharField whose value is encrypted at rest."""

    def get_prep_value(self, value):
        value = super().get_prep_value(value)
        if not value:
            return value
        return encrypt_str(value)

    def from_db_value(self, value, expression, connection):
        if not value:
            return value
        return decrypt_str(value)


class EncryptedJSONField(models.TextField):
    """A JSON-valued field whose serialized form is encrypted at rest.

    Not a JSONField subclass: the fields this is used for (e.g. cookie_data)
    are only ever read/written as a whole Python object, never via JSON-path
    DB lookups, so a plain encrypted-text column avoids fighting Django's
    JSON-aware SQL lookups.
    """

    def get_prep_value(self, value):
        if value is None:
            return value
        return encrypt_str(json.dumps(value))

    def from_db_value(self, value, expression, connection):
        if not value:
            return None
        return json.loads(decrypt_str(value))

    def to_python(self, value):
        if value is None or not isinstance(value, str):
            return value
        return json.loads(decrypt_str(value))
