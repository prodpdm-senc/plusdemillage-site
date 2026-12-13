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
# bouton de langue
p = re.sub(r'<a class="btn" id="langsw"[^>]*>[^<]*</a>',
           '<a class="btn" id="langsw" href="/simulateur/" hreflang="fr" lang="fr" aria-label="Version française" title="Version française">FR</a>', p, count=1)
# liens vers le site principal : versions anglaises
p = p.replace('href="https://plusdemillage.com/resultats/"', 'href="https://plusdemillage.com/en/results/"')
p = p.replace('href="https://plusdemillage.com">', 'href="https://plusdemillage.com/en/">')
os.makedirs(os.path.join(ROOT, 'en'), exist_ok=True)
open(os.path.join(ROOT, 'en', 'index.html'), 'w', encoding='utf-8').write(p)
print('en/index.html généré')
