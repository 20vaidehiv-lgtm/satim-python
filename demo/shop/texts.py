"""The words of the demo shop. Those of the payment pages come from the package."""

from typing import Any

from django.http import HttpRequest
from django.utils.translation import get_language

TEXTS = {
    "fr": {
        "banner": "Démonstration : aucun film, aucune banque, aucun argent.",
        "code": "Voir le code",
        "tagline": "Ciné-club en plein air",
        "intro": "Achetez une place avec une fausse carte et choisissez vous-même la réponse "
        "de la banque.",
        "buy": "Acheter",
        "seats": "Places",
        "seat": "la place",
        "captcha": "Combien font",
        "unavailable": "Le paiement n'est pas disponible pour le moment. Réessayez plus tard.",
        "order": "Commande",
        "waiting": "En attente du paiement",
        "waiting_text": "Vous avez fermé la page de paiement ? La boutique demande elle-même le "
        "résultat à la banque toutes les dix secondes.",
        "go_pay": "Aller à la page de paiement",
        "paid": "Votre billet",
        "receipt": "Voir le reçu",
        "refused": "Paiement non abouti",
        "again": "Essayer encore",
        "cancelled": "Billet annulé et remboursé",
        "part_refunded": "Remboursé en partie",
        "home": "Toutes les séances",
        "staff_title": "Côté boutique",
        "staff": "Connectez-vous à l'administration avec demo / demo pour chercher ce paiement "
        "et le rembourser.",
        "staff_link": "Ouvrir l'administration",
        "no_email": "Cette démonstration n'envoie aucun e-mail.",
        "terms": "Conditions de vente",
        "terms_text": "Ceci est une démonstration. Rien n'est vendu, rien n'est livré et aucune "
        "carte n'est demandée. Les données sont effacées à chaque redémarrage.",
    },
    "en": {
        "banner": "Demo: no film, no bank, no money.",
        "code": "See the code",
        "tagline": "Open-air film club",
        "intro": "Buy a seat with a fake card and choose the bank's answer yourself.",
        "buy": "Buy",
        "seats": "Seats",
        "seat": "per seat",
        "captcha": "How much is",
        "unavailable": "Payment is not available right now. Try again later.",
        "order": "Order",
        "waiting": "Waiting for the payment",
        "waiting_text": "Did you close the payment page? The shop asks the bank for the result "
        "by itself, every ten seconds.",
        "go_pay": "Go to the payment page",
        "paid": "Your ticket",
        "receipt": "See the receipt",
        "refused": "Payment not completed",
        "again": "Try again",
        "cancelled": "Ticket cancelled and refunded",
        "part_refunded": "Partially refunded",
        "home": "All screenings",
        "staff_title": "The shop's side",
        "staff": "Log in to the admin with demo / demo to find this payment and refund it.",
        "staff_link": "Open the admin",
        "no_email": "This demo does not send any e-mail.",
        "terms": "Terms of sale",
        "terms_text": "This is a demo. Nothing is sold, nothing is delivered and no card is "
        "asked for. The data is erased at each restart.",
    },
    "ar": {
        "banner": "عرض تجريبي: لا أفلام ولا بنك ولا أموال.",
        "code": "عرض الشيفرة",
        "tagline": "نادي سينما في الهواء الطلق",
        "intro": "اشتر مقعدا ببطاقة وهمية واختر بنفسك رد البنك.",
        "buy": "شراء",
        "seats": "المقاعد",
        "seat": "للمقعد",
        "captcha": "كم يساوي",
        "unavailable": "الدفع غير متاح حاليا. حاول مرة أخرى لاحقا.",
        "order": "الطلب",
        "waiting": "في انتظار الدفع",
        "waiting_text": "هل أغلقت صفحة الدفع؟ يسأل المتجر البنك عن النتيجة بنفسه كل عشر ثوان.",
        "go_pay": "الذهاب إلى صفحة الدفع",
        "paid": "تذكرتك",
        "receipt": "عرض الوصل",
        "refused": "لم يكتمل الدفع",
        "again": "حاول مرة أخرى",
        "cancelled": "تم إلغاء التذكرة واسترجاع المبلغ",
        "part_refunded": "تم استرجاع جزء من المبلغ",
        "home": "كل العروض",
        "staff_title": "من جهة المتجر",
        "staff": "ادخل إلى لوحة الإدارة بالحساب demo / demo للبحث عن هذا الدفع واسترجاع مبلغه.",
        "staff_link": "فتح لوحة الإدارة",
        "no_email": "لا يرسل هذا العرض التجريبي أي بريد إلكتروني.",
        "terms": "شروط البيع",
        "terms_text": "هذا عرض تجريبي. لا شيء يباع ولا شيء يسلم ولا تطلب أي بطاقة. "
        "تمحى البيانات عند كل إعادة تشغيل.",
    },
}


def language() -> str:
    code = (get_language() or "")[:2]
    return code if code in TEXTS else "fr"


def context(request: HttpRequest) -> dict[str, Any]:
    code = language()
    return {"t": TEXTS[code], "lang": code, "dir": "rtl" if code == "ar" else "ltr"}
