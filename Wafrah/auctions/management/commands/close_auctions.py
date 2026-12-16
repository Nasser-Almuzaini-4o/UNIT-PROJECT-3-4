from django.core.management.base import BaseCommand

from auctions.services import close_expired_auctions


# Close expired auctions command
class Command(BaseCommand):
    help = "Activate started auctions, close ended ones and expire seller decisions."

    def handle(self, *args, **options):
        closed = close_expired_auctions()
        self.stdout.write(self.style.SUCCESS(f"Closed {closed} auction(s)."))