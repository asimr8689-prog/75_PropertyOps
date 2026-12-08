from django.core.management.base import BaseCommand

from leasing.services import expire_leases


class Command(BaseCommand):
    help = "Mark active leases whose end date has passed as expired and release their units."

    def handle(self, *args, **options):
        count = expire_leases()
        self.stdout.write(self.style.SUCCESS(f"Expired {count} lease(s)."))
