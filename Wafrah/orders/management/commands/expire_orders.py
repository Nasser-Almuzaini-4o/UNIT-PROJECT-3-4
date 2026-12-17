from django.core.management.base import BaseCommand

from orders.services import expire_orders


# Expire unpaid orders command
class Command(BaseCommand):
    help = "Expire unpaid orders past their payment deadline and release their assets."

    def handle(self, *args, **options):
        expired = expire_orders()
        self.stdout.write(self.style.SUCCESS(f"Expired {expired} order(s)."))