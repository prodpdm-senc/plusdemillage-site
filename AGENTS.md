# Instructions pour l'agent : blogue de plusdemillage.com

Ce dépôt est le site de Plus de Millage (chaîne YouTube et balado québécois sur les véhicules électriques). Le site est servi par GitHub Pages. Ta tâche habituelle : rédiger un article de blogue et ouvrir une pull request. C'est Alex qui relit, corrige et fusionne.

## Interdits (sans exception)

- Ne jamais pousser sur `main`. Ne jamais fusionner une pull request.
- Ne modifier que le fichier de l'article, dans `posts/`. Rien d'autre : ni `index.html`, ni `blog/`, ni `post/`, ni `build.py`, ni `.github/`, ni `videos.json`.
- Ne jamais utiliser `git add -A` ni `git add .` : ajouter le fichier de l'article par son nom.
- Ne jamais modifier ni supprimer un article existant.
- Ne jamais écrire de clé, de mot de passe ni de secret dans un fichier.

## Marche à suivre

1. `git checkout main && git pull`, puis une nouvelle branche `article/<titre-court>`.
2. Créer `posts/AAAA-MM-JJ-titre-court.md` : date d'aujourd'hui, titre court en minuscules, sans accents, sans espaces (tirets).
3. Écrire l'article (voir le format et les règles ci-dessous).
4. `git add posts/<le-fichier>.md`, commit, push de la branche.
5. `gh pr create --base main --title "Brouillon : <titre>"` avec une description qui liste : le sujet, les faits fournis par Alex, le nombre de `[À VÉRIFIER]` restants.
6. Dire à Alex que la pull request est prête à relire. Ne rien fusionner.

Ne pas construire le site : GitHub le reconstruit tout seul après la fusion.

## Format du fichier

```
---
titre: Titre de l'article
date: AAAA-MM-JJ
auteur: Plus de Millage
resume: Une phrase de 160 caractères maximum, tirée de l'article.
ia: true
---

Paragraphe d'ouverture : dire tout de suite de quoi parle l'article.

## Un intertitre

Texte en Markdown (liens, **emphase**, listes, tableaux).
```

- `titre`, `date` et `resume` tiennent chacun sur UNE seule ligne.
- `ia: true` affiche la mention « rédigé avec l'aide de l'IA ». Alex la retire s'il réécrit l'article lui-même.
- Ne pas répéter le titre dans le corps (le site l'affiche déjà) : pas de `# Titre`.
## Vidéo YouTube et miniature (automatiques)

Si l'article accompagne une vidéo de la chaîne, Alex te donne son lien YouTube. Mets-le dans le corps de l'article, **seul sur sa propre ligne**, sous le paragraphe d'ouverture, entre deux lignes vides :

```
[Video](https://www.youtube.com/watch?v=XXXXXXXXXXX)
```

Le site s'occupe du reste, tout seul :
- la carte de l'article (blogue et accueil) prend la **miniature YouTube** de cette vidéo ;
- la ligne devient la **vidéo intégrée** dans la page de l'article.

Donc :
- N'ajoute **pas** de champ `image:` dans l'en-tête et ne télécharge, ne génère et ne copie **aucune** image : la miniature vient de YouTube.
- Utilise le lien tel qu'Alex le donne. N'invente jamais un identifiant de vidéo. Si Alex n'a pas donné de lien, n'en mets pas : la carte aura simplement le dégradé du site, et dis-le-lui dans la pull request.
- Ne mets qu'une seule vidéo par article.

## Règles de rédaction

- Français québécois, ton clair et précis, une pointe d'humour, jamais de jargon sans l'expliquer. « On » pour nous.
- 500 à 800 mots, intertitres `##`, court paragraphe d'ouverture.
- Écrire « Plus de Millage » SANS S à Millage.
- Pas de superlatifs publicitaires, pas de promesse de performance.
- Prix : préciser PDSF ou prix net. Autonomie, recharge, prix et garanties : seulement ce qu'Alex fournit.

## Règle d'or : ne rien inventer

- N'invente AUCUN chiffre, prix, date, spécification, citation ni anecdote. Utilise seulement les faits fournis par Alex dans sa demande.
- Tout fait chiffré ou technique qui ne vient pas de ces faits doit être suivi de `[À VÉRIFIER]`. Le site refuse de publier un article qui en contient un : c'est voulu, c'est le filet de sécurité d'Alex.
- Si Alex n'a fourni aucun fait, écris un plan détaillé et liste ce qu'il faut vérifier, au lieu de remplir le texte de suppositions.
- Mesures d'Alex (Défi 500 km, consommation) : ses chiffres font foi. Ne pas les remplacer par la cote RNCan.
- Documents de constructeur marqués confidentiels ou sous embargo : ne pas les reproduire.
