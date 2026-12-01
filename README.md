# Plus de Millage : site web

Site statique (HTML/CSS) hébergé sur GitHub Pages à `plusdemillage.com`.
Une petite étape de construction (`build.py`) remplit l'accueil et le blogue à partir de fichiers simples.

## Contenu du dépôt
| Fichier / dossier | Rôle |
|---|---|
| `index.html` | Page d'accueil (logo et favicon intégrés). Les zones `<!-- VIDEOS -->`, `<!-- POSTS -->` et `<!-- BLOGNAV -->` sont remplies par `build.py` : ne pas les modifier à la main |
| `videos.json` | Les cartes vidéo de l'accueil |
| `posts/` | Les articles du blogue (un fichier Markdown par article) |
| `blog/` | Pages du blogue, **générées** : ne pas modifier à la main |
| `build.py` | Construit les cartes, le blogue et le fil « Derniers articles » |
| `scripts/generate_post.py` | Brouillon d'article avec Grok (voir plus bas) |
| `.github/workflows/` | Les deux automatisations |
| `404.html`, `CNAME`, `.nojekyll`, `img/` | Page d'erreur, domaine, réglage Pages, miniatures |

## 1. Ajouter ou changer une vidéo
Modifier `videos.json` (une entrée par carte) :

```json
{
  "titre": "Kia EV5 : notre premier contact",
  "type": "Premier contact",
  "description": "Une phrase.",
  "url": "https://www.youtube.com/watch?v=XXXXXXXXXXX"
}
```

- Si `url` est un lien de vidéo YouTube, **la miniature est prise automatiquement** : rien d'autre à faire.
- Sinon, ajouter `"image": "img/nom-du-fichier.jpg"` et déposer le JPG (16:9) dans `img/`.
- L'ordre du fichier est l'ordre sur la page. Sans image, la carte affiche un fond de couleur.

Dès que le changement arrive dans `main`, le site se reconstruit tout seul (Actions → « Reconstruire le site »).

## 2. Publier un article
Voir `posts/LISEZ-MOI.md`. En résumé : copier `posts/_exemple.md`, le renommer
`AAAA-MM-JJ-titre.md`, remplir l'en-tête et écrire en Markdown. Un article qui contient
`[À VÉRIFIER]` n'est jamais publié.

## 3. Brouillons d'articles avec Grok
Actions → « Brouillon d'article (Grok) » → *Run workflow*, puis donner le **sujet** et, si possible,
les **faits vérifiés** à utiliser. Grok écrit un brouillon et l'envoie dans une **pull request** :
rien n'est publié tant que vous ne l'avez pas relue et fusionnée.

Réglages à faire une seule fois dans GitHub :
1. Settings → Secrets and variables → Actions → *New repository secret* : `XAI_API_KEY` (votre clé xAI).
2. Même page, onglet *Variables* : `XAI_MODEL` avec le nom exact du modèle xAI à utiliser
   (à vérifier dans la console xAI ; sans cette variable, le script essaie `grok-4`).
3. Settings → Actions → General → *Workflow permissions* : cocher
   « Allow GitHub Actions to create and approve pull requests ».

Garde-fous : Grok n'a pas le droit d'inventer un chiffre ni une citation (tout fait non fourni est marqué
`[À VÉRIFIER]`, ce qui bloque la publication), l'article porte `ia: true` (mention « rédigé avec l'aide de
l'IA », à retirer si vous préférez) et la pull request contient une liste de contrôle.

## Tester localement
```
pip install markdown
python build.py
```

## À compléter dans index.html
- Liens des pages Courbes de recharge, Dashboard énergétique et Confidentialité (adresses provisoires)
- Liens Instagram et X (actuellement `#`)
- Lien du balado (Spotify / Apple Podcasts) si disponible

## Mise en ligne
Settings → Pages → Deploy from a branch → `main` / root, puis « Custom domain » : `plusdemillage.com`.
DNS chez GoDaddy : 4 enregistrements A (185.199.108.153, .109.153, .110.153, .111.153) pour `@`, et un CNAME `www`
vers `<utilisateur>.github.io`. Ne pas toucher au CNAME `simulateur` ni aux enregistrements MX/TXT (courriel).
