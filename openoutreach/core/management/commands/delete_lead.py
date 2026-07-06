from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = (
        "Erase a single Lead (and its cascaded Deals/ChatMessages) by "
        "LinkedIn public identifier, and ask the contacts hub to suppress it."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--public-identifier",
            required=True,
            help="The Lead's LinkedIn public_identifier.",
        )
        parser.add_argument(
            "--yes",
            action="store_true",
            help="Skip confirmation prompt.",
        )

    def handle(self, *args, **options):
        from openoutreach.contacts.service import suppress
        from openoutreach.crm.models import Deal, Lead

        public_identifier = options["public_identifier"]

        try:
            lead = Lead.objects.get(public_identifier=public_identifier)
        except Lead.DoesNotExist:
            raise CommandError(f"No Lead with public_identifier={public_identifier!r}")

        deal_count = Deal.objects.filter(lead=lead).count()
        self.stdout.write(f"Will delete Lead {public_identifier!r} and {deal_count} Deal(s) "
                          f"(cascading to their ChatMessages), then ask the contacts hub to "
                          f"suppress {public_identifier!r}.")

        if not options["yes"]:
            confirm = input("\nProceed? [y/N] ")
            if confirm.lower() != "y":
                self.stdout.write("Aborted.")
                return

        lead.delete()
        suppress(public_identifier)

        self.stdout.write(self.style.SUCCESS(f"Erased {public_identifier!r}."))
