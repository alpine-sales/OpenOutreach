# tests/core/test_delete_lead.py
"""The delete_lead management command: per-lead GDPR-style erasure — deletes
the Lead (cascading Deals/ChatMessages) and asks the contacts hub to suppress
it (see openoutreach/contacts/service.py:suppress)."""
from io import StringIO
from unittest.mock import patch

import pytest
from django.core.management import CommandError, call_command

from openoutreach.core.models import Campaign
from openoutreach.crm.models import Deal, Lead
from tests.factories import DealFactory, LeadFactory


@pytest.mark.django_db
class TestDeleteLead:
    def test_deletes_lead_and_cascades_to_deal(self):
        campaign = Campaign.objects.create(name="c1")
        lead = LeadFactory(public_identifier="jane-doe")
        deal = DealFactory(lead=lead, campaign=campaign)

        with patch("openoutreach.contacts.service.suppress") as suppress:
            call_command("delete_lead", "--public-identifier=jane-doe", "--yes", stdout=StringIO())

        assert not Lead.objects.filter(pk=lead.pk).exists()
        assert not Deal.objects.filter(pk=deal.pk).exists()
        suppress.assert_called_once_with("jane-doe")

    def test_missing_lead_raises(self):
        with pytest.raises(CommandError):
            call_command("delete_lead", "--public-identifier=does-not-exist", "--yes", stdout=StringIO())

    def test_without_yes_prompts_and_aborts_on_no(self):
        LeadFactory(public_identifier="jane-doe")
        with patch("builtins.input", return_value="n"), \
             patch("openoutreach.contacts.service.suppress") as suppress:
            call_command("delete_lead", "--public-identifier=jane-doe", stdout=StringIO())
        assert Lead.objects.filter(public_identifier="jane-doe").exists()
        suppress.assert_not_called()
