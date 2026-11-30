import os

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = ("Create or update the super admin from ADMIN_USERNAME and ADMIN_PASSWORD (environment variables or "
            "--username/--password). Safe to run on every start: with nothing set it does nothing.")

    def add_arguments(self, parser):
        parser.add_argument("--username")
        parser.add_argument("--password")

    def handle(self, *args, **opts):
        username = opts["username"] or os.environ.get("ADMIN_USERNAME", "")
        password = opts["password"] or os.environ.get("ADMIN_PASSWORD", "")
        if not username and not password:
            self.stdout.write("ADMIN_USERNAME / ADMIN_PASSWORD not set: no admin created.")
            return
        if not username or not password:
            raise CommandError("Set both ADMIN_USERNAME and ADMIN_PASSWORD.")
        try:
            validate_password(password)
        except ValidationError as e:
            raise CommandError("Password rejected: " + " ".join(e.messages))
        User = get_user_model()
        user, created = User.objects.get_or_create(username=username)
        user.is_staff = user.is_superuser = user.is_active = True
        user.set_password(password)
        user.save()
        self.stdout.write(f"Super admin '{username}' {'created' if created else 'updated'}.")
