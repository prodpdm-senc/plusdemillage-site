# Plus de Millage : site web

Page d'accueil statique (HTML/CSS), hébergée sur GitHub Pages.

## Contenu
- `index.html` : la page d'accueil (logo et favicon intégrés au fichier)
- `404.html` : page d'erreur à l'image du site
- `CNAME` : domaine personnalisé (`plusdemillage.com`)
- `img/` : miniatures des vidéos, en JPG 16:9 (voir ci-dessous)
- `.nojekyll` : désactive Jekyll

## Miniatures
Déposer dans `img/` :
- `simulateur-defi-500km.jpg`
- `porsche-macan-gts.jpg`
- `kia-ev5.jpg`
- `mitsubishi-eclipse-sportback.jpg`

Pour changer une carte, modifier la variable `--img` de la ligne `.thumb` correspondante dans `index.html`,
ainsi que le lien `href` de la carte (adresse de la vidéo YouTube).

## À compléter dans index.html
- Liens des pages Courbes de recharge, Dashboard énergétique et Confidentialité (adresses provisoires)
- Liens Instagram et X (actuellement `#`)
- Lien du balado (Spotify / Apple Podcasts) si disponible

## Mise en ligne
Settings → Pages → Deploy from a branch → `main` / root, puis « Custom domain » : `plusdemillage.com`.
DNS : 4 enregistrements A (185.199.108.153, .109.153, .110.153, .111.153) pour `@`, et un CNAME `www` vers `<utilisateur>.github.io`.
Ne pas toucher au CNAME `simulateur` ni aux enregistrements MX/TXT (courriel).
