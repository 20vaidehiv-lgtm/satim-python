# satim-python

Accepter les paiements par carte **CIB** et **Edahabia** dans n'importe quelle application Python avec SATIM, la passerelle de paiement algérienne.

[English version](README.md)

> **En cours de développement.** Rien n'est encore utilisable. La feuille de route indique ce qui est fait.

## Ce que le paquet fera

- **Client de base :** créer, confirmer, vérifier et rembourser un paiement, en mode synchrone ou asynchrone, dans tout projet Python.
- **Paiements inachevés :** SATIM ne rappelle pas votre application ; le paquet revérifiera donc les paiements quand le client ferme la page.
- **Faux serveur SATIM :** tester des paiements acceptés, refusés et abandonnés sans compte marchand.
- **Django, FastAPI et Flask :** des éléments prêts à l'emploi au-dessus du client de base.

L'argent va de SATIM au marchand. Ce paquet ne détient jamais d'argent et ne voit jamais les numéros de carte : le client les saisit sur la page de SATIM.

## Feuille de route

- [x] Mise en place du projet
- [ ] Client de base
- [ ] Faux serveur SATIM
- [ ] Django : modèle de paiement, administration, pages de retour, reçu, commande de revérification
- [ ] Boutique de démonstration
- [ ] FastAPI et Flask
- [ ] Première version sur PyPI

## Avertissement

Projet indépendant, sans lien avec SATIM ni le GIE Monétique, ni approuvé ou certifié par eux. Chaque marchand doit toujours passer les tests officiels avant la mise en production.

## Licence

[MIT](LICENSE)
