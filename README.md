# Plus de Millage : site web

Site statique (HTML/CSS) hébergé sur GitHub Pages à `plusdemillage.com`.
Une petite étape de construction (`build.py`) remplit l'accueil et le blogue à partir de fichiers simples.

## Contenu du dépôt
| Fichier / dossier | Rôle |
|---|---|
| `index.html` | Page d'accueil (logo et favicon intégrés). Les zones `<!-- VIDEOS -->`, `<!-- POSTS -->` et `<!-- BLOGNAV -->` sont remplies par `build.py` : ne pas les modifier à la main |
| `videos.json` | Liste de secours des vidéos de l'accueil (utilisée seulement si YouTube ne répond pas) |
| `posts/` | Les articles du blogue en français (un fichier Markdown par article) |
| `posts/en/` | Les mêmes articles en anglais, **même nom de fichier** |
| `i18n/` | `accueil_en.json` (textes de l'accueil anglais) et `videos_en.json` (titres de vidéos en anglais) |
| `en/` | Version anglaise du site, **générée** : ne pas modifier à la main |
| `blog/` | Pages du blogue, **générées** : ne pas modifier à la main |
| `build.py` | Construit les cartes, le blogue, le fil « Derniers articles », la page méthodologie, les flux RSS, le SEO (canonical, Open Graph, JSON-LD), `robots.txt`, `sitemap.xml`, `llms.txt`, `favicon.ico` et la feuille `/assets/style.css` |
| `assets/site.css` | CSS commun du site (source). `build.py` le copie dans `/assets/style.css` avec les `@font-face` locaux |
| `assets/fonts/` | Polices auto-hébergées (Anton, Montserrat, JetBrains Mono), sous-ensembles latin et latin-ext |
| `robots.txt`, `sitemap.xml`, `llms.txt`, `feed.xml`, `favicon.ico` | Générés par `build.py` : ne pas les modifier à la main |
| `methodologie/`, `en/methodology/` | Page « Méthodologie du Défi 500 km », **générée** : ne pas la modifier à la main |
| `scripts/generate_post.py` | Brouillon d'article avec Grok (voir plus bas) |
| `.github/workflows/` | Les deux automatisations |
| `404.html`, `CNAME`, `.nojekyll`, `img/` | Page d'erreur, domaine, réglage Pages, miniatures |

## 1. Les vidéos de l'accueil (automatique)
La section « À l'écran cette semaine » affiche les **4 dernières vidéos de la chaîne YouTube** (sans les Shorts),
avec leur miniature. Rien à faire : le site va les chercher chaque jour vers 4 h (heure de Montréal) dans le fil public
de la chaîne et se reconstruit seul s'il y a du nouveau. Pour forcer la mise à jour : Actions → « Reconstruire le site »
→ Run workflow.

`videos.json` ne sert que de secours si YouTube ne répond pas. Le blogue est indépendant de cette section.

## 1b. Version anglaise
Le site est bilingue : français à la racine, anglais sous `/en/`, avec un bouton FR/EN dans l'en-tête qui mène à la page jumelle.

- **Article** : même nom de fichier dans `posts/en/` (mêmes clés d'en-tête). Un article sans version anglaise n'apparaît que sur le site français.
- **Titre d'une vidéo** : ajouter `"IDVIDEO": "English title"` dans `i18n/videos_en.json` (l'identifiant est la fin du lien YouTube). Sans entrée, le titre reste en français sur la page anglaise.
- **Textes de l'accueil** : `i18n/accueil_en.json` (paires « texte français exact », « texte anglais »). Si on modifie un texte français de `index.html`, la construction affiche un AVERTISSEMENT avec la phrase à mettre à jour, et ce passage reste en français sur la page anglaise (le site n'est pas bloqué).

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
`[À VÉRIFIER]`, ce qui bloque la publication) et la pull request contient une liste de contrôle.

## Tester localement
```
pip install markdown
python build.py
```

## À compléter dans index.html
- - Liens Instagram et X (actuellement `#`)

## Mise en ligne
Settings → Pages → Deploy from a branch → `main` / root, puis « Custom domain » : `plusdemillage.com`.
DNS chez GoDaddy : 4 enregistrements A (185.199.108.153, .109.153, .110.153, .111.153) pour `@`, et un CNAME `www`
vers `<utilisateur>.github.io`. Ne pas toucher au CNAME `simulateur` ni aux enregistrements MX/TXT (courriel).
