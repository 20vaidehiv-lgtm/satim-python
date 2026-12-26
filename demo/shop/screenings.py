"""What the demo sells. The films do not exist."""

from dataclasses import dataclass
from datetime import date, timedelta

from django.utils import timezone


@dataclass(frozen=True, slots=True)
class Screening:
    slug: str
    days_from_now: int
    time: str
    price: int
    titles: dict[str, str]
    notes: dict[str, str]

    @property
    def date(self) -> date:
        return timezone.localdate() + timedelta(days=self.days_from_now)


SCREENINGS = {
    screening.slug: screening
    for screening in (
        Screening(
            "last-tram",
            3,
            "20:30",
            600,
            {"fr": "Le dernier tram", "en": "The last tram", "ar": "الترام الأخير"},
            {
                "fr": "Une nuit de grève, onze passagers, un seul conducteur.",
                "en": "A night of strike, eleven passengers, one driver.",
                "ar": "ليلة إضراب، أحد عشر راكبا وسائق واحد.",
            },
        ),
        Screening(
            "salt",
            5,
            "18:00",
            800,
            {"fr": "Le sel et le vent", "en": "Salt and wind", "ar": "الملح والريح"},
            {
                "fr": "Deux sœurs reprennent la barque de leur père.",
                "en": "Two sisters take over their father's boat.",
                "ar": "أختان تستعيدان قارب والدهما.",
            },
        ),
        Screening(
            "night",
            10,
            "21:00",
            1500,
            {"fr": "La nuit des courts", "en": "Night of the shorts", "ar": "ليلة الأفلام القصيرة"},
            {
                "fr": "Neuf courts métrages en plein air, thé offert.",
                "en": "Nine short films in the open air, tea included.",
                "ar": "تسعة أفلام قصيرة في الهواء الطلق، والشاي مجاني.",
            },
        ),
    )
}
