# openoutreach/emails/admin.py
from django.contrib import admin

from openoutreach.core.admin_utils import MaskSecretFieldsMixin
from openoutreach.emails.models import Mailbox


@admin.register(Mailbox)
class MailboxAdmin(MaskSecretFieldsMixin, admin.ModelAdmin):
    list_display = ("from_address", "host", "port", "daily_limit", "sent_today")
    search_fields = ("from_address", "username")
    mask_fields = ("password",)
