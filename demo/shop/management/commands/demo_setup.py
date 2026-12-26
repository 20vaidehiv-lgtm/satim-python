from typing import Any

from django.contrib.auth.models import Permission, User
from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Start again from an empty demo: the fake bank forgets its orders too."

    def handle(self, *args: Any, **options: Any) -> None:
        call_command("migrate", verbosity=0)
        call_command("flush", interactive=False, verbosity=0)
        user = User.objects.create_user("demo", password="demo", is_staff=True)
        user.user_permissions.set(
            Permission.objects.filter(codename__in=("view_payment", "refund_payment"))
        )
        self.stdout.write("The demo is ready. Admin account: demo / demo")
