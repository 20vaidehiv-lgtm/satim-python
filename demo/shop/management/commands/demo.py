from typing import Any

from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Prepare the demo and run it on http://127.0.0.1:8000"

    def handle(self, *args: Any, **options: Any) -> None:
        call_command("demo_setup")
        # One process only: the fake bank keeps its orders in memory.
        call_command("runserver", "127.0.0.1:8000", use_reloader=False)
