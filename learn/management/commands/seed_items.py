from django.core.management.base import BaseCommand

from learn.services import seed_items


class Command(BaseCommand):
    help = "Create or refresh the 40-item, 3-language item bank."

    def handle(self, *args, **opts):
        self.stdout.write(f"Item bank ready: {seed_items()} items")
