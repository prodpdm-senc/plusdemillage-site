"""Génère en/index.html (version anglaise) à partir de index.html (français, référence).
La page anglaise est la même application : <base href="/simulateur/"> pour les chemins relatifs, html lang="en",
métadonnées traduites. Le texte de l'interface est traduit à l'affichage par i18n.js.
  python3 scripts/build_en.py"""
import os, re
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
src = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()

TITRE = '500 km Challenge Simulator | Plus de Millage'
DESC = ("Range simulator for the Plus de Millage 500 km Challenge route: LaSalle → Lévis (exit 314) → return, at 110 km/h (509 km), "
        "based on NRCan ratings.")
FR_DESC = "Simulateur d'autonomie pour le trajet du Défi 500 km de Plus de Millage : LaSalle → Lévis (sortie 314) → retour, à 110 km/h (509 km), selon les cotes RNCan."
assert FR_DESC in src, "description française introuvable"

p = src
p = p.replace('<html lang="fr-CA">', '<html lang="en-CA">', 1)
p = p.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<base href="/simulateur/">', 1)
p = p.replace('Simulateur Défi 500 km | Plus de Millage', TITRE)
p = p.replace(FR_DESC, DESC)
p = p.replace('"inLanguage": "fr-CA"', '"inLanguage": "en-CA"').replace('"name": "Simulateur Défi 500 km"', '"name": "500 km Challenge Simulator"')
p = p.replace('href="https://plusdemillage.com/simulateur/"', 'href="https://plusdemillage.com/simulateur/en/"')
p = p.replace('content="https://plusdemillage.com/simulateur/"', 'content="https://plusdemillage.com/simulateur/en/"')
p = p.replace('"url": "https://plusdemillage.com/simulateur/"', '"url": "https://plusdemillage.com/simulateur/en/"')
p = p.replace('content="fr_CA"', 'content="en_CA"')
# les trois liens hreflang restent identiques sur les deux pages
p = re.sub(r'<link rel="alternate" hreflang="fr-CA" href="[^"]*">', '<link rel="alternate" hreflang="fr-CA" href="https://plusdemillage.com/simulateur/">', p)
p = re.sub(r'<link rel="alternate" hreflang="x-default" href="[^"]*">', '<link rel="alternate" hreflang="x-default" href="https://plusdemillage.com/simulateur/">', p)
# en-tête et pied de page du site : versions anglaises (mêmes pages que plusdemillage.com/en/)
def _bloc(html, debut, fin, remplacement):
    i = html.index(debut); j = html.index(fin, i) + len(fin)
    return html[:i] + remplacement + html[j:]

HEADER_FR_DEBUT = '<nav class="st-nav" aria-label="Navigation principale">'
p = _bloc(p, HEADER_FR_DEBUT, '</nav>', """<nav class="st-nav" aria-label="Main navigation">
      <a href="/en/#videos">Videos</a>
      <a href="/en/#outils">Tools</a>
      <a href="/en/blog/">Blog</a><a href="/en/methodology/">Methodology</a><a href="/en/data/">Data</a>
      <a href="/en/#podcast">Podcast</a>
      <a href="/en/about/">About</a>
      <a href="/en/#contact">Contact</a>
    </nav>""")
p = p.replace('<a class="st-logo" href="/" aria-label="Plus de Millage, accueil">', '<a class="st-logo" href="/en/" aria-label="Plus de Millage, home">')
p = p.replace('>S’abonner</a>', '>Subscribe</a>')
p = re.sub(r'<a class="st-lang" id="langsw"[^>]*>[^<]*</a>',
           '<a class="st-lang" id="langsw" href="/simulateur/" hreflang="fr" lang="fr" aria-label="Version française" title="Version française">FR</a>', p, count=1)
p = p.replace('aria-label="Passer au thème clair" data-label-light="Passer au thème clair" data-label-dark="Passer au thème sombre"',
              'aria-label="Switch to light theme" data-label-light="Switch to light theme" data-label-dark="Switch to dark theme"')
p = _bloc(p, '<footer class="st-foot">', '</footer>', """<footer class="st-foot">
  <div class="st-foot-in">
    <span>© 2026 Production Plus de Millage SENC</span>
    <nav aria-label="Footer">
      <a href="https://www.youtube.com/@PlusdeMillage">YouTube</a>
      <a href="https://www.instagram.com/plusdemillage/" rel="noopener">Instagram</a>
      <a href="https://x.com/charlesalexg" rel="noopener">X</a>
      <a href="/en/about/">About</a>
      <a href="/en/privacy/">Privacy</a>
      <button type="button" class="pdm-revoir">Cookies</button>
    </nav>
  </div>
</footer>""")
# liens vers le site principal : versions anglaises
p = p.replace('href="https://plusdemillage.com/resultats/"', 'href="https://plusdemillage.com/en/results/"')
p = p.replace('href="https://plusdemillage.com">', 'href="https://plusdemillage.com/en/">')
# polices du site : assets/fonts/faces.css avec des chemins absolus (le simulateur n'utilise pas assets/style.css)
faces = open(os.path.join(ROOT, '..', 'assets', 'fonts', 'faces.css'), encoding='utf-8').read().replace('url("fonts/', 'url("/assets/fonts/')
open(os.path.join(ROOT, 'pdm-fonts.css'), 'w', encoding='utf-8').write(
    '/* Généré par scripts/build_en.py à partir de assets/fonts/faces.css : ne pas modifier à la main. */\n' + faces)
os.makedirs(os.path.join(ROOT, 'en'), exist_ok=True)
open(os.path.join(ROOT, 'en', 'index.html'), 'w', encoding='utf-8').write(p)
print('en/index.html généré')
