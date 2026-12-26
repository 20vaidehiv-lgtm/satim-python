from django.apps import AppConfig
from django.core.signals import setting_changed


class SatimConfig(AppConfig):
    name = "satim.django"
    label = "satim"
    verbose_name = "SATIM payments"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self) -> None:
        from satim.django import checks, conf  # noqa: F401 - registers the checks

        setting_changed.connect(conf.forget_client)
