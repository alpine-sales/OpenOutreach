# openoutreach/core/admin_utils.py
"""Reusable Django Admin mixin for masking secret fields (API keys, passwords).

Field-level encryption at rest (core/fields.py) doesn't hide a value from the
Admin form — the ORM decrypts transparently, so it would still render as
plain text there. This mixin swaps in a password-style widget that never
displays the existing value, and preserves it when the form is submitted
with the field left blank (mirroring auth.User's own password-change UX).
"""
from __future__ import annotations

from django.forms.widgets import PasswordInput


class _MaskedSecretWidget(PasswordInput):
    def __init__(self, attrs=None):
        attrs = {"placeholder": "(unchanged — leave blank to keep current value)", **(attrs or {})}
        super().__init__(attrs=attrs, render_value=False)


class MaskSecretFieldsMixin:
    """Set ``mask_fields = ("api_key", ...)`` on a ModelAdmin to mask them."""

    mask_fields: tuple[str, ...] = ()

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name in self.mask_fields:
            kwargs["widget"] = _MaskedSecretWidget
        return super().formfield_for_dbfield(db_field, request, **kwargs)

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if obj is not None:
            for field in self.mask_fields:
                if field in form.base_fields:
                    form.base_fields[field].required = False
        return form

    def save_form(self, request, form, change):
        obj = super().save_form(request, form, change)
        if change:
            original = self.model.objects.get(pk=obj.pk)
            for field in self.mask_fields:
                if not form.cleaned_data.get(field):
                    setattr(obj, field, getattr(original, field))
        return obj
