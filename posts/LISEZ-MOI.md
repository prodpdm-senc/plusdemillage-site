# Articles du blogue

Un fichier Markdown par article, nommé `AAAA-MM-JJ-titre-court.md`
(par exemple `2026-12-15-autonomie-en-hiver.md`).

Copiez `_exemple.md`, renommez-le et remplissez l'en-tête :

| Champ      | Rôle                                                            |
|------------|-----------------------------------------------------------------|
| `titre`    | Titre de l'article (obligatoire)                                |
| `date`     | Date de publication, `AAAA-MM-JJ` (obligatoire)                 |
| `resume`   | Une phrase, affichée sur les cartes                             |
| `auteur`   | Nom affiché (par défaut : Plus de Millage)                      |
| `brouillon`| `true` pour garder l'article hors du site                       |
| `ia`       | `true` pour afficher la mention « rédigé avec l'aide de l'IA »  |

Dès que le fichier arrive dans la branche `main`, le site se reconstruit tout seul
(Actions → « Reconstruire le site »). Il n'y a rien d'autre à faire.

## Garde-fous

- Un article qui contient le texte `[À VÉRIFIER]` n'est **pas publié**. Le module Grok
  place cette balise à côté de tout chiffre ou fait qu'il n'a pas reçu de votre part.
  Vérifiez, retirez la balise, puis fusionnez.
- Les fichiers dont le nom commence par `_` sont ignorés.
