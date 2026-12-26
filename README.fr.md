# satim-python

Accepter les paiements par carte **CIB** et **Edahabia** dans n'importe quelle application Python avec SATIM, la passerelle de paiement algérienne.

[English version](README.md)

> **Version alpha, testée uniquement sur un simulateur.** Nous n'avons pas de compte SATIM : le code suit la documentation publique et n'a jamais parlé à la vraie passerelle. Il n'est pas encore sur PyPI.

## L'essayer en deux minutes

Il faut [uv](https://docs.astral.sh/uv/), mais pas de compte SATIM.

```bash
uv sync
uv run python -m satim.fake              # premier terminal : le faux serveur SATIM
uv run python examples/quickstart.py     # second terminal : un paiement du début à la fin
```

Ouvrez l'adresse affichée et choisissez la fin du paiement : accepté, refusé, abandonné, ou payé par un client qui ne revient jamais.

Ou lancez toute une [boutique de démonstration](demo/README.md), avec reçus, remboursements et administration, sur <http://127.0.0.1:8000> :

```bash
uv run --no-dev --group demo python demo/manage.py demo
```

## L'utiliser

```python
from satim import SatimClient

satim = SatimClient(
    username="fake",
    password="fake",
    terminal_id="E000000001",
    base_url="http://127.0.0.1:8765/payment/rest",
)

order = satim.register(order_number="CMD0001", amount=1500, return_url="https://shop.dz/return")
# Enregistrez order.order_id, puis envoyez le client vers order.form_url

payment = satim.confirm(order.order_id)
if payment.is_paid and payment.amount == 1500:
    ...  # Livrez la commande, une seule fois
```

- **Les montants sont en dinars**, en `int` ou `Decimal`. Un `float` est refusé.
- **Ne faites jamais confiance à la page de retour.** Le client peut ouvrir son adresse sans payer : seul `confirm()` dit la vérité.
- **Confirmez aussi pour les clients qui ne reviennent jamais.** SATIM ne rappelle pas votre application et annule un paiement que personne ne confirme.
- **`satim.status(order_id)`** lit un paiement sans le confirmer, et **`satim.refund(order_id, 500)`** rembourse.
- **Gardez une seule langue.** `language="ar"`, `"fr"` (par défaut) ou `"en"` se donne au client, ou à chaque appel : la même pour `register` et `confirm`.
- **Asynchrone :** `AsyncSatimClient` a les mêmes appels, avec `await`.

Une carte refusée est un résultat normal : `payment.is_refused`, avec le texte de SATIM pour le client dans `payment.message`. Les vrais problèmes lèvent une `SatimError` :

| Erreur | Sens |
|---|---|
| `SatimValidationError` | Données incorrectes. Rien n'a été envoyé. |
| `SatimApiError` | SATIM a refusé l'appel. Voir `code` et `message`. |
| `SatimConnectionError` | Pas de réponse. L'appel a pu aboutir quand même : vérifiez le paiement avant de refaire un remboursement. |
| `SatimResponseError` | Une réponse illisible. Même conseil. |

## Tester votre application

Le faux serveur fonctionne aussi dans vos tests, sur un port libre :

```python
from satim import SatimClient
from satim.fake import FakeSatim


def test_payment():
    with FakeSatim() as fake, SatimClient(**fake.settings) as satim:
        order = satim.register(order_number="A1", amount=1500, return_url="https://shop.dz/return")
        fake.pay(order.order_id)  # ou fake.refuse(...), ou fake.expire(...)
        assert satim.confirm(order.order_id).is_paid
```

## Django

```python
from satim.django.models import Payment
from satim.django.signals import payment_paid


def pay(request, order):
    payment = Payment.objects.start(request=request, amount=order.total, reference=str(order.pk))
    return redirect(payment.form_url)


@receiver(payment_paid)  # envoyé une seule fois, quand SATIM dit que l'argent a été pris
def deliver(payment, **kwargs):
    Order.objects.filter(pk=payment.reference).update(is_paid=True)
```

Vous avez aussi la page de résultat avec son reçu (impression, PDF, e-mail) en arabe, français et anglais, une administration qui cherche et rembourse les paiements, et `manage.py satim_reconcile` pour les clients qui ne reviennent jamais. Voir le [guide Django](docs/django.md) (en anglais).

## FastAPI et Flask

```python
from satim.fastapi import satim_router  # ou : from satim.flask import satim_blueprint

app.include_router(satim_router(satim, merchant="My shop", on_result=on_result), prefix="/payments")
```

Ces routes reçoivent le client, demandent le résultat à SATIM, appellent votre fonction `on_result(payment)` et affichent le reçu avec son PDF. Voir le [guide](docs/fastapi-and-flask.md) (en anglais) et les [exemples](examples).

## Avec un vrai compte

Utilisez vos identifiants et, comme `base_url`, `CERTIFICATION_URL` (par défaut), `STAGING_URL` ou `PRODUCTION_URL`. Les sources publiques ne sont pas d'accord sur certaines adresses : comparez-les avec le guide fourni par SATIM. Tout est modifiable :

```python
from satim import Endpoints, SatimClient

SatimClient(..., base_url="https://...", endpoints=Endpoints(confirm="/confirmOrder.do"))
```

L'argent va de SATIM au marchand. Ce paquet ne détient jamais d'argent et ne voit jamais les numéros de carte : le client les saisit sur la page de SATIM.

## Feuille de route

- [x] Mise en place du projet
- [x] Client de base, synchrone et asynchrone
- [x] Faux serveur SATIM
- [x] Django : modèle de paiement, administration, pages de retour, reçu, commande qui revérifie les paiements inachevés
- [x] [Boutique de démonstration](demo/README.md), à lancer sur votre ordinateur
- [x] FastAPI et Flask
- [ ] Première version sur PyPI

## Avertissement

Projet indépendant, sans lien avec SATIM ni le GIE Monétique, ni approuvé ou certifié par eux. Chaque marchand doit toujours passer les tests officiels avant la mise en production.

## Licence

[MIT](LICENSE)
