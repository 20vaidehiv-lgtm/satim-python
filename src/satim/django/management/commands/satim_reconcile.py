import time
from argparse import ArgumentParser
from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.db import Error as DatabaseProblem
from django.db import close_old_connections

from satim.django.models import reconcile
from satim.errors import SatimError


class Command(BaseCommand):
    help = (
        "Check the unfinished payments at SATIM. Run it every few minutes: SATIM cancels a "
        "payment that nobody confirms."
    )

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument(
            "--every", type=int, metavar="SECONDS", help="Do not stop: check again after a pause."
        )

    def handle(self, *args: Any, **options: Any) -> None:
        pause = options["every"]
        if pause is not None and pause < 1:
            raise CommandError("--every must be at least 1 second")
        while True:
            close_old_connections()  # the database may have restarted during the pause
            try:
                counts = reconcile()
            except SatimError as error:
                if pause is None:
                    raise CommandError(f"SATIM does not answer: {error}") from error
                self.stderr.write(f"SATIM does not answer: {error}")
            except DatabaseProblem as error:
                if pause is None:
                    raise
                self.stderr.write(f"The database does not answer: {error}")
            else:
                summary = ", ".join(f"{count} {state}" for state, count in sorted(counts.items()))
                self.stdout.write(summary or "Nothing to check")
            if pause is None:
                return
            time.sleep(pause)
