#!/usr/bin/env python3
"""Reconstruit le site Plus de Millage.

- Cartes vidéo de l'accueil : les dernières vidéos de la chaîne YouTube (secours : videos.json)
- Blogue : un fichier Markdown par article dans posts/, publié dans blog/
- Version anglaise : posts/en/ (mêmes noms de fichiers), i18n/accueil_en.json (textes de l'accueil)
  et i18n/videos_en.json (titres de vidéos), publiées dans en/
- Fil « Derniers articles » de l'accueil et lien « Blogue » du menu
- Page « À propos » (/a-propos/ et /en/about/)
- Page « Méthodologie du Défi 500 km » (/methodologie/ et /en/methodology/)
- Fiche par essai du Défi 500 km (/resultats/<slug>/ et /en/results/<slug>/)
- Flux RSS du blogue (/feed.xml et /en/feed.xml)
- SEO : canonical, Open Graph, Twitter Card, JSON-LD, robots.txt, sitemap.xml, llms.txt, favicon.ico
- Polices locales (Anton, Montserrat, JetBrains Mono) et feuille /assets/style.css
- Mention discrète en bas du pied de page (français sur les pages FR, anglais sur /en/)
- Redirections des anciennes adresses Wix encore vues dans Search Console
- Mesure d'audience : script de consentement (Loi 25) juste après <head> ; la balise Google ne charge qu'après accord

Usage : python build.py   (nécessite : pip install markdown)
Le script est sans danger à relancer : le résultat est toujours le même.
"""
import hashlib
import html
import json
import re
import shutil
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from email.utils import format_datetime
from pathlib import Path

import markdown

import resultats

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "index.html"
CHAINE = "https://www.youtube.com/@PlusdeMillage/videos"
FIL_YOUTUBE = "https://www.youtube.com/feeds/videos.xml?channel_id=UCa2FsBpzMkMDrsYoWxh0Y4g"
NB_VIDEOS = 4
FLAG = "[À VÉRIFIER]"
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre"]
MOIS_EN = ["January", "February", "March", "April", "May", "June", "July",
           "August", "September", "October", "November", "December"]
SITE = "https://plusdemillage.com"
# Date de publication de la page méthodologie (stable d'une construction à l'autre).
DATE_METHODE = date(2026, 12, 3)
# Date de publication de la page À propos.
DATE_APROPOS = date(2026, 12, 10)
# Date de publication de la page de mesures du Défi 500 km.
DATE_DONNEES = date(2026, 12, 10)

# Textes de l'interface par langue (le contenu de l'accueil anglais vient de i18n/accueil_en.json)
UI = {
    "fr": {"blog": "Blogue", "latest": "Derniers articles", "all": "Tous les articles", "none": "Aucun article pour le moment.",
           "back": "← Tous les articles", "video": "Vidéo", "switch": "EN", "switch_label": "English version",
           "blog_title": "Blogue | Plus de Millage",
           "blog_desc": "Articles de Plus de Millage sur les véhicules électriques au Québec.",
           "ia": "Cet article a été rédigé avec l’aide de l’IA, puis relu et approuvé par l’équipe de Plus de Millage.",
           "trad": "", "video_title": "Vidéo YouTube", "prefix": "",
           "disclaimer": ("Ce site web a été développé à l'aide d'outils d'intelligence artificielle propres "
                          "à l'équipe de Plus de Millage et entraînés avec les données de Plus de Millage. "
                          "Le contenu est original et produit par les auteurs de ce site, Alexandre Gosselin "
                          "et Gabriel Cyr.")},
    "en": {"blog": "Blog", "latest": "Latest articles", "all": "All articles", "none": "No articles yet.",
           "back": "← All articles", "video": "Video", "switch": "FR", "switch_label": "Version française",
           "blog_title": "Blog | Plus de Millage",
           "blog_desc": "Plus de Millage articles about electric vehicles in Quebec.",
           "ia": "This article was written with the help of AI, then reviewed and approved by the Plus de Millage team.",
           "trad": "This article was translated from French with the help of AI.",
           "video_title": "YouTube video", "prefix": "en/",
           "disclaimer": ("This website was developed using artificial intelligence tools unique to the "
                          "Plus de Millage team and trained with Plus de Millage data. The content is original "
                          "and produced by the authors of this site, Alexandre Gosselin and Gabriel Cyr.")},
}
# Fonds de secours des cartes vidéo (affichés si l'image ne charge pas)
GRADIENTS = [("#2b2b26", "#121210"), ("#17353a", "#0b1415"),
             ("#3a3314", "#14120a"), ("#26301f", "#0e120b")]


def esc(valeur):
    return html.escape(str(valeur), quote=True)


def date_fr(d):
    return "%d %s %d" % (d.day, MOIS[d.month - 1], d.year)


def date_lang(d, lang):
    if lang == "en":
        return "%s %d, %d" % (MOIS_EN[d.month - 1], d.day, d.year)
    return date_fr(d)


# ---------------------------------------------------------------- vidéos
def youtube_id(url):
    m = re.search(r"(?:youtu\.be/|[?&]v=|/shorts/|/embed/)([\w-]{11})", url or "")
    return m.group(1) if m else None


def videos_youtube():
    """Les dernières vidéos de la chaîne (sans les Shorts), lues dans le fil public de YouTube.
    Renvoie None si YouTube ne répond pas : on se rabat alors sur videos.json."""
    ns = {"a": "http://www.w3.org/2005/Atom"}
    try:
        req = urllib.request.Request(FIL_YOUTUBE, headers={"User-Agent": "plusdemillage-site/1.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            racine = ET.fromstring(r.read())
        videos = []
        for e in racine.findall("a:entry", ns):
            lien = e.find("a:link", ns).get("href")
            if "/shorts/" in lien:
                continue
            videos.append({"titre": e.find("a:title", ns).text.strip(), "url": lien,
                           "date": date.fromisoformat(e.find("a:published", ns).text[:10])})
            if len(videos) == NB_VIDEOS:
                break
        return videos or None
    except Exception as err:
        print("YouTube indisponible (%s) : videos.json utilisé" % err)
        return None


def charger_json(chemin):
    p = ROOT / chemin
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def video_cards(videos, lang="fr"):
    titres_en = charger_json("i18n/videos_en.json") if lang == "en" else {}
    racine = "../" if lang == "en" else ""
    cartes = []
    for i, v in enumerate(videos):
        url = v.get("url") or CHAINE
        image = v.get("image")
        style = ""
        vid = youtube_id(url)
        if image:
            # chemin absolu : le CSS est dans /assets/style.css, un chemin relatif y serait lu depuis /assets/
            chemin = image if image.startswith(("http://", "https://", "/")) else "/" + image
            style += "--img:url('%s');" % esc(chemin)
        if vid:
            # Miniatures YouTube : HD si elle existe, sinon format moyen
            if not image:
                style += "--img:url('https://i.ytimg.com/vi/%s/maxresdefault.jpg');" % vid
            style += "--img2:url('https://i.ytimg.com/vi/%s/mqdefault.jpg');" % vid
        c1, c2 = GRADIENTS[i % len(GRADIENTS)]
        style += "--c1:%s;--c2:%s" % (c1, c2)
        titre = titres_en.get(vid, v.get("titre", ""))
        etiquette = date_lang(v["date"], lang) if v.get("date") else UI[lang]["video"]
        resume = ('\n          <p>%s</p>' % esc(v["description"])) if v.get("description") else ""
        cartes.append(
            '        <a class="video" href="%s">\n'
            '          <div class="thumb" style="%s"><span class="play"></span></div>\n'
            '          <span class="tag">%s</span>\n'
            '          <h3>%s</h3>%s\n'
            '        </a>' % (esc(url), style, esc(etiquette), esc(titre), resume))
    return "\n".join(cartes)


# ---------------------------------------------------------------- articles
def lire_article(chemin):
    brut = chemin.read_text(encoding="utf-8")
    meta, corps = {}, brut
    m = re.match(r"---\s*\n(.*?)\n---\s*\n(.*)$", brut, re.S)
    if m:
        for ligne in m.group(1).splitlines():
            if ":" in ligne:
                cle, val = ligne.split(":", 1)
                meta[cle.strip().lower()] = val.strip().strip('"').strip("'")
        corps = m.group(2)
    nom = chemin.stem
    mn = re.match(r"(\d{4}-\d{2}-\d{2})-(.+)$", nom)
    try:
        d = date.fromisoformat(meta.get("date") or (mn.group(1) if mn else ""))
    except ValueError:
        d = None
    slug = mn.group(2) if mn else nom
    return {"fichier": chemin.name, "meta": meta, "corps": corps, "date": d, "slug": slug}


def charger_articles(lang="fr"):
    articles = []
    dossier = ROOT / "posts" / ("en" if lang == "en" else "")
    for chemin in sorted(dossier.glob("*.md")):
        if chemin.name.startswith("_") or chemin.name.upper().startswith("LISEZ"):
            continue
        a = lire_article(chemin)
        if a["date"] is None or not a["meta"].get("titre"):
            print("IGNORÉ  %s : il manque 'titre' ou 'date' dans l'en-tête" % chemin.name)
            continue
        if a["meta"].get("brouillon", "").lower() in ("true", "oui", "1"):
            print("IGNORÉ  %s : brouillon: true" % chemin.name)
            continue
        if (FLAG in a["corps"] or FLAG in a["meta"].get("resume", "")
                or FLAG in a["meta"].get("titre_seo", "") or FLAG in a["meta"].get("description_seo", "")):
            print("BLOQUÉ  %s : contient %s, à relire avant publication" % (chemin.name, FLAG))
            continue
        articles.append(a)
    articles.sort(key=lambda a: a["date"], reverse=True)
    return articles


def vignette_article(a, racine):
    """Style de miniature : image de l'article, sinon miniature YouTube de sa vidéo, sinon dégradé."""
    c1, c2 = GRADIENTS[a["date"].toordinal() % len(GRADIENTS)]
    style = ""
    image = a["meta"].get("image")
    vid = youtube_id(a["corps"])
    if image:
        # chemin absolu : le CSS est dans /assets/style.css, un chemin relatif y serait lu depuis /assets/
        chemin = image if image.startswith(("http://", "https://", "/")) else "/" + image
        style += "--img:url('%s');" % esc(chemin)
    elif vid:
        style += "--img:url('https://i.ytimg.com/vi/%s/maxresdefault.jpg');" % vid
    if vid:
        style += "--img2:url('https://i.ytimg.com/vi/%s/mqdefault.jpg');" % vid
    return style + "--c1:%s;--c2:%s" % (c1, c2)


def carte_article(a, prefixe, racine, lang="fr"):
    return ('        <a class="post" href="%s%s/">\n'
            '          <div class="thumb" style="%s"></div>\n'
            '          <span class="tag">%s</span>\n'
            '          <h3>%s</h3>\n'
            '          <p>%s</p>\n'
            '        </a>' % (prefixe, esc(a["slug"]), vignette_article(a, racine), date_lang(a["date"], lang),
                              esc(a["meta"]["titre"]), esc(a["meta"].get("resume", ""))))


def section_accueil(articles, lang="fr"):
    if not articles:
        return ""
    u = UI[lang]
    racine = "../" if lang == "en" else ""
    cartes = "\n".join(carte_article(a, "blog/", racine, lang) for a in articles[:3])
    return ('  <section id="blogue" style="padding-top:0">\n'
            '    <div class="wrap">\n'
            '      <div class="head">\n'
            '        <div><span class="eyebrow">%s</span><h2>%s</h2></div>\n'
            '        <a class="btn btn-line" href="blog/">%s</a>\n'
            '      </div>\n'
            '      <div class="posts">\n%s\n      </div>\n'
            '    </div>\n'
            '  </section>' % (u["blog"], u["latest"], u["all"], cartes))


def remplacer_bloc(texte, nom, contenu):
    motif = re.compile(r"(<!--\s*%s:START\s*-->).*?(<!--\s*%s:END\s*-->)" % (nom, nom), re.S)
    if not motif.search(texte):
        sys.exit("Repère <!-- %s:START --> introuvable dans index.html" % nom)
    sep = "\n" if "\n" in contenu else ""
    return motif.sub(lambda m: m.group(1) + sep + contenu + sep + m.group(2), texte, count=1)


# ---------------------------------------------------------------- liens entre langues
def poser_alternates(entete, alternates):
    """Remplace les <link rel="alternate" hreflang> de l'en-tête (vide : aucun)."""
    entete = re.sub(r'<link rel="alternate" hreflang="[^"]*" href="[^"]*">\n?', "", entete)
    if not alternates:
        return entete
    lignes = "".join('<link rel="alternate" hreflang="%s" href="%s">\n' % (h, esc(u)) for h, u in alternates)
    return re.sub(r'(<meta name="description" content=".*?">\n)', lambda m: m.group(1) + lignes, entete, count=1)


def lien_langue(lang, href):
    u = UI[lang]
    return ('<a class="lang-switch" href="%s" hreflang="%s" lang="%s" aria-label="%s">%s</a>'
            % (esc(href), "fr" if lang == "en" else "en", "fr" if lang == "en" else "en", u["switch_label"], u["switch"]))


def poser_lien_langue(bloc, lang, href):
    return re.sub(r'<a class="lang-switch"[^>]*>.*?</a>', lambda m: lien_langue(lang, href), bloc, count=1, flags=re.S)


def alternates_paire(chemin_fr, chemin_en):
    return [("fr-CA", SITE + chemin_fr), ("en", SITE + chemin_en), ("x-default", SITE + chemin_fr)]


def nav_blogue(lang, articles):
    """Lien du blogue dans l'en-tête. Méthodologie, Données et le guide sont des cartes de la section Outils."""
    if not articles:
        return ""
    return '<a href="blog/">%s</a>' % UI[lang]["blog"]


def date_rfc822(d):
    """Jour de publication, exprimé à minuit UTC (les articles n'ont pas d'heure)."""
    return format_datetime(datetime(d.year, d.month, d.day, tzinfo=timezone.utc), usegmt=True)


# ---------------------------------------------------------------- SEO, sitemap, redirections
SEO_DEBUT = "<!-- SEO:START -->"
SEO_FIN = "<!-- SEO:END -->"
IMAGE_EQUIPE = "/img/equipe.webp"
IMAGE_EQUIPE_W = 698
IMAGE_EQUIPE_H = 524
# Identifiants stables : les pages se relient par @id, sans répéter toute la fiche.
ID_ORG = SITE + "/#organization"
ID_ALEX = SITE + "/#alexandre-gosselin"
ID_GABRIEL = SITE + "/#gabriel-cyr"
# Chaîne YouTube, site et les autres profils déjà liés dans le site (le simulateur est maintenant dans /simulateur/).
# Aucun Q-id Wikidata de l'organisation n'est donné dans les sources : on n'en invente pas.
SAME_AS = [
    "https://www.youtube.com/@plusdemillage",
    SITE + "/",
    "https://www.instagram.com/plusdemillage/",
    "https://x.com/charlesalexg",
]
# Profils d'Alexandre Gosselin. Aucun sameAs pour Gabriel Cyr : son Wikidata, s'il existe,
# n'est pas dans les sources, et son LinkedIn n'a pas été validé.
SAME_AS_ALEX = [
    "https://www.wikidata.org/wiki/Q141630776",
    "https://ecoloauto.com/author/alexandre-gosselin/",
    "https://motorillustrated.com/author/alexandre-gosselin/",
    "https://www.linkedin.com/in/alexandre-gosselin-ing-9124759a/",
]
URL_ALEX = SITE + "/a-propos/#alexandre-gosselin"
URL_GABRIEL = SITE + "/a-propos/#gabriel-cyr"
PERSONNES = {
    "fr": {
        "alex_job": "Cofondateur, ingénieur mécanique, animateur et producteur exécutif",
        "alex_desc": (
            "Cofondateur de Plus de Millage. Ingénieur mécanique, il anime les essais "
            "et en est le producteur exécutif. Il signe aussi des articles pour Ecoloauto "
            "et Motor Illustrated, et fait partie de l'équipe de rédaction de L'Annuel "
            "de l'automobile 2027 (fiches techniques VÉ)."
        ),
        "gabriel_job": "Cofondateur, ingénieur mécanique et coanimateur",
        "gabriel_desc": (
            "Cofondateur de Plus de Millage. Ingénieur mécanique, il coanime la chaîne "
            "et participe aux essais et aux vidéos explicatives."
        ),
    },
    "en": {
        "alex_job": "Co-founder, mechanical engineer, host and executive producer",
        "alex_desc": (
            "Co-founder of Plus de Millage. A mechanical engineer, he hosts the road tests "
            "and is the executive producer. He also writes for Ecoloauto and Motor Illustrated, "
            "and is a member of the L'Annuel de l'automobile 2027 editorial team (EV specification sheets)."
        ),
        "gabriel_job": "Co-founder, mechanical engineer and co-host",
        "gabriel_desc": (
            "Co-founder of Plus de Millage. A mechanical engineer, he co-hosts the channel "
            "and takes part in the tests and the explainer videos."
        ),
    },
}
DESC_ORG = {
    "fr": (
        "Média québécois d'essais de véhicules électriques et hybrides en conditions réelles. "
        "Cofondé par les ingénieurs mécaniques Alexandre Gosselin et Gabriel Cyr. "
        "Défi 500 km : aller-retour LaSalle–Lévis à 110 km/h. Consommation, recharge et autonomie en hiver."
    ),
    "en": (
        "Quebec media for real-world electric and hybrid vehicle testing, "
        "co-founded by mechanical engineers Alexandre Gosselin and Gabriel Cyr. "
        "The 500 km Challenge is a LaSalle–Lévis round trip at 110 km/h. "
        "Consumption, charging and winter range."
    ),
}
EMAIL = "info@plusdemillage.com"
SIMULATEUR = SITE + "/simulateur/"
TABLEAU_BORD = "https://prodpdm-senc.github.io/Hydro_quebec_dashboard/"
BALADO = "https://www.youtube.com/playlist?list=PLGt8UUiVi4yVIH0jVKUwIOBLZZPzzdh5Z"

# Anciennes adresses Wix qui reçoivent encore des impressions dans Search Console.
# (dossier servi par GitHub Pages, destination sur le site actuel)
REDIRECTIONS_WIX = [
    ("contact", "/#contact"),
    # L'ancienne adresse Wix accentuée. /a-propos/ est maintenant la vraie page.
    ("à-propos", "/a-propos/"),
    ("courbes-de-recharge", "/resultats/"),
    ("dashboard-énergétique", "/#outils"),
    ("dashboard-energetique", "/#outils"),
    ("s-projects-basic", "/"),
    ("general-4", "/"),
]


def retirer_bloc_seo(texte):
    return re.sub(r"\n?%s.*?%s\n?" % (re.escape(SEO_DEBUT), re.escape(SEO_FIN)), "\n", texte, count=1, flags=re.S)


def json_ld(graph):
    brut = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":"))
    return '<script type="application/ld+json">%s</script>' % brut.replace("<", "\\u003c")


def organisation(lang="fr"):
    return {
        "@type": ["NewsMediaOrganization", "Organization"],
        "@id": ID_ORG,
        "name": "Plus de Millage",
        "url": SITE + "/",
        "email": EMAIL,
        "foundingDate": "2020",
        "description": DESC_ORG[lang],
        "inLanguage": "fr-CA",
        "areaServed": {
            "@type": "AdministrativeArea",
            "name": "Quebec" if lang == "en" else "Québec",
            "addressCountry": "CA",
        },
        "logo": {"@type": "ImageObject", "url": SITE + "/favicon.ico"},
        "sameAs": SAME_AS,
        "founder": [{"@id": ID_ALEX}, {"@id": ID_GABRIEL}],
        "mainEntityOfPage": SITE + ("/en/about/" if lang == "en" else "/a-propos/"),
    }


def personne_alex(lang):
    fiche = PERSONNES[lang]
    return {
        "@type": "Person",
        "@id": ID_ALEX,
        "name": "Alexandre Gosselin",
        "url": URL_ALEX,
        "jobTitle": fiche["alex_job"],
        "description": fiche["alex_desc"],
        "worksFor": {"@id": ID_ORG},
        "sameAs": SAME_AS_ALEX,
    }


def personne_gabriel(lang):
    fiche = PERSONNES[lang]
    return {
        "@type": "Person",
        "@id": ID_GABRIEL,
        "name": "Gabriel Cyr",
        "url": URL_GABRIEL,
        "jobTitle": fiche["gabriel_job"],
        "description": fiche["gabriel_desc"],
        "worksFor": {"@id": ID_ORG},
    }


def personnes(lang):
    return [personne_alex(lang), personne_gabriel(lang)]


def reference_auteur(nom):
    """Relie l'auteur du front matter à une entité connue. Le nom exact fait foi."""
    nom = (nom or "").strip() or "Plus de Millage"
    if nom == "Alexandre Gosselin":
        return {"@id": ID_ALEX}
    if nom == "Gabriel Cyr":
        return {"@id": ID_GABRIEL}
    if nom == "Plus de Millage":
        return {"@id": ID_ORG}
    return {"@type": "Organization", "name": nom, "url": SITE + "/"}


def fil_ariane(crumbs):
    """crumbs : liste de (nom, url absolue)."""
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": nom, "item": url}
            for i, (nom, url) in enumerate(crumbs)
        ],
    }


def nom_accueil(lang):
    return "Home" if lang == "en" else "Accueil"


def url_accueil(lang):
    return SITE + ("/en/" if lang == "en" else "/")


def poser_seo(page, lang, canon, og_type, graph, image=None, autre_langue=True):
    page = retirer_bloc_seo(page)
    m_titre = re.search(r"<title>(.*?)</title>", page, re.S)
    m_desc = re.search(r'<meta name="description" content="(.*?)">', page, re.S)
    if not m_titre or not m_desc:
        sys.exit("Titre ou meta description introuvable pour %s" % canon)
    titre = html.unescape(m_titre.group(1))
    description = html.unescape(m_desc.group(1))
    locale = "en_CA" if lang == "en" else "fr_CA"
    if image is None:
        image = {"url": SITE + IMAGE_EQUIPE, "width": IMAGE_EQUIPE_W, "height": IMAGE_EQUIPE_H,
                 "alt": "Alexandre Gosselin and Gabriel Cyr" if lang == "en" else "Alexandre Gosselin et Gabriel Cyr"}
    flux = SITE + ("/en/feed.xml" if lang == "en" else "/feed.xml")
    titre_flux = "Plus de Millage — Blog" if lang == "en" else "Plus de Millage — Blogue"
    lignes = [
        '<link rel="alternate" type="application/rss+xml" title="%s" href="%s">' % (esc(titre_flux), esc(flux)),
        '<link rel="canonical" href="%s">' % esc(canon),
        '<meta property="og:title" content="%s">' % esc(titre),
        '<meta property="og:description" content="%s">' % esc(description),
        '<meta property="og:type" content="%s">' % esc(og_type),
        '<meta property="og:url" content="%s">' % esc(canon),
        '<meta property="og:site_name" content="Plus de Millage">',
        '<meta property="og:locale" content="%s">' % locale,
    ]
    if autre_langue:
        lignes.append('<meta property="og:locale:alternate" content="%s">' % ("fr_CA" if lang == "en" else "en_CA"))
    lignes.append('<meta property="og:image" content="%s">' % esc(image["url"]))
    if image.get("width"):
        lignes.append('<meta property="og:image:width" content="%d">' % image["width"])
        lignes.append('<meta property="og:image:height" content="%d">' % image["height"])
    if image.get("alt"):
        lignes.append('<meta property="og:image:alt" content="%s">' % esc(image["alt"]))
    lignes += [
        '<meta name="twitter:card" content="summary_large_image">',
        '<meta name="twitter:title" content="%s">' % esc(titre),
        '<meta name="twitter:description" content="%s">' % esc(description),
        '<meta name="twitter:image" content="%s">' % esc(image["url"]),
        json_ld(graph),
    ]
    bloc = SEO_DEBUT + "\n" + "\n".join(lignes) + "\n" + SEO_FIN + "\n"
    if "</head>" not in page:
        sys.exit("Balise </head> introuvable pour %s" % canon)
    return page.replace("</head>", bloc + "</head>", 1)


def description_page(page):
    m = re.search(r'<meta name="description" content="(.*?)">', page, re.S)
    return html.unescape(m.group(1)) if m else ""


def graph_accueil(lang, description):
    url = url_accueil(lang)
    return [
        organisation(lang),
        {
            "@type": "WebSite",
            "@id": url + "#website",
            "name": "Plus de Millage",
            "url": url,
            "inLanguage": "en" if lang == "en" else "fr-CA",
            "description": description,
            "publisher": {"@id": ID_ORG},
        },
        *personnes(lang),
    ]


def image_article(a):
    image = a["meta"].get("image")
    if not image:
        return None
    if image.startswith("http://") or image.startswith("https://"):
        url = image
    else:
        url = SITE + "/" + image.lstrip("/")
    return {"url": url, "alt": a["meta"]["titre"]}


def graph_article(a, lang, url):
    blog = SITE + ("/en/blog/" if lang == "en" else "/blog/")
    nom_blog = "Blog" if lang == "en" else "Blogue"
    auteur = a["meta"].get("auteur") or "Plus de Millage"
    noeud = {
        "@type": "BlogPosting",
        "headline": a["meta"]["titre"],
        "description": a["meta"].get("resume", ""),
        "datePublished": a["date"].isoformat(),
        "inLanguage": "en" if lang == "en" else "fr-CA",
        "mainEntityOfPage": url,
        "url": url,
        "author": reference_auteur(auteur),
        "publisher": {"@id": ID_ORG},
    }
    image = image_article(a)
    if image:
        noeud["image"] = image["url"]
    return [
        noeud,
        organisation(lang),
        *personnes(lang),
        fil_ariane([(nom_accueil(lang), url_accueil(lang)), (nom_blog, blog), (a["meta"]["titre"], url)]),
    ]


def graph_fil(lang, nom, url):
    return [fil_ariane([(nom_accueil(lang), url_accueil(lang)), (nom, url)])]


def ecrire_robots():
    (ROOT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % SITE, encoding="utf-8")


def ecrire_sitemap(articles, essais=None):
    entrees = [
        (SITE + "/", None),
        (SITE + "/en/", None),
        (SITE + "/blog/", None),
        (SITE + "/en/blog/", None),
        (SITE + "/resultats/", None),
        (SITE + "/en/results/", None),
    ]
    for d in essais or []:
        entrees.append((SITE + "/resultats/%s/" % d["slug"], None))
        entrees.append((SITE + "/en/results/%s/" % d["slug"], None))
    entrees += [
        (SITE + "/a-propos/", DATE_APROPOS.isoformat()),
        (SITE + "/en/about/", DATE_APROPOS.isoformat()),
        (SITE + "/methodologie/", DATE_METHODE.isoformat()),
        (SITE + "/en/methodology/", DATE_METHODE.isoformat()),
        (SITE + "/donnees/", DATE_DONNEES.isoformat()),
        (SITE + "/en/data/", DATE_DONNEES.isoformat()),
        (SITE + "/confidentialite/", None),
        (SITE + "/en/privacy/", None),
        (SITE + "/simulateur/", None),
        (SITE + "/simulateur/en/", None),
        (SITE + "/guides/vus-electriques-compacts-2027/", None),
        (SITE + "/en/guides/compact-electric-suvs-2027/", None),
    ]
    en_par_slug = {a["slug"]: a for a in articles["en"]}
    fr_slugs = {a["slug"] for a in articles["fr"]}
    for a in articles["fr"]:
        entrees.append((SITE + "/blog/%s/" % a["slug"], a["date"].isoformat()))
        jumelle = en_par_slug.get(a["slug"])
        if jumelle:
            entrees.append((SITE + "/en/blog/%s/" % a["slug"], jumelle["date"].isoformat()))
    for a in articles["en"]:
        if a["slug"] not in fr_slugs:
            entrees.append((SITE + "/en/blog/%s/" % a["slug"], a["date"].isoformat()))
    lignes = ['<?xml version="1.0" encoding="UTF-8"?>',
              '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, lastmod in entrees:
        lignes.append("  <url>")
        lignes.append("    <loc>%s</loc>" % esc(loc))
        if lastmod:
            lignes.append("    <lastmod>%s</lastmod>" % lastmod)
        lignes.append("  </url>")
    lignes.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(lignes) + "\n", encoding="utf-8")


def ecrire_llms(articles, essais=None):
    def ligne(a, prefixe, lang):
        # Espace avant le deux-points en français seulement.
        sep = ": " if lang == "en" else " : "
        return "- [%s](%s%s/) (%s)%s%s" % (
            a["meta"]["titre"], SITE, prefixe + a["slug"], a["date"].isoformat(), sep, a["meta"].get("resume", ""))
    def ligne_fiche(d, lang, prefixe):
        sep = ": " if lang == "en" else " : "
        return "- [%s](%s%s%s/)%s%s" % (
            resultats.titre_fiche(d, lang), SITE, prefixe, d["slug"], sep, resultats.description_fiche(d, lang))
    fr = "\n".join(ligne(a, "/blog/", "fr") for a in articles["fr"])
    en = "\n".join(ligne(a, "/en/blog/", "en") for a in articles["en"])
    fiches_fr = "\n".join(ligne_fiche(d, "fr", "/resultats/") for d in (essais or []))
    fiches_en = "\n".join(ligne_fiche(d, "en", "/en/results/") for d in (essais or []))
    texte = """# Plus de Millage

> Essais de véhicules électriques au Québec : consommation réelle, recharge et autonomie en hiver.

Alexandre Gosselin et Gabriel Cyr, ingénieurs mécaniques, animent Plus de Millage depuis 2020. Le média est consacré à l’automobile et surtout à la transition vers les véhicules électrifiés. Le site est en français (Québec), avec une version anglaise.

Contact : %s

## Cofondateurs

Alexandre Gosselin est cofondateur de Plus de Millage, ingénieur mécanique, animateur et producteur exécutif. Il essaie des véhicules électriques au Québec, signe des articles pour Ecoloauto et Motor Illustrated, et fait partie de l’équipe de rédaction de L’Annuel de l’automobile 2027 (fiches techniques VÉ).

- [Wikidata](%s)
- [Ecoloauto](%s)
- [Motor Illustrated](%s)
- [LinkedIn](%s)
- [Page À propos](%s/a-propos/#alexandre-gosselin)

Gabriel Cyr est cofondateur, ingénieur mécanique (ing.) et coanimateur. Il coanime la chaîne et participe aux essais.

- [Page À propos](%s/a-propos/#gabriel-cyr)

## Défi 500 km

Un aller-retour LaSalle ⇄ Lévis. Un défi et un simulateur adaptés du 1000 km Challenge de Bjørn Nyland. Une seule question : votre véhicule y arrive-t-il?

- [Simulateur Défi 500 km](%s)
- [Résultats du Défi 500 km](%s/resultats/) : tous les véhicules testés, avec le temps total, les recharges, la consommation et les conditions de chaque essai.
- [500 km Challenge results](%s/en/results/)
- Fiches d'essai : une page par essai du tableau, sous /resultats/<slug>/ et /en/results/<slug>/. Le slug est formé du constructeur, du modèle et de la saison. Les chiffres sont ceux du fichier de résultats.
- [Méthodologie du Défi 500 km](%s/methodologie/) : aller-retour LaSalle–Lévis au Québec, dans des conditions réelles. Le simulateur est calibré sur les essais réels du Défi 500 km de Plus de Millage.
- [500 km Challenge methodology](%s/en/methodology/)
- [Mesures du Défi 500 km](%s/donnees/) : les essais du fichier, avec le trajet, la température, la consommation et l'écart avec la cote Route de RNCan. CSV téléchargeable.
- [500 km Challenge measurements](%s/en/data/)

## Pages

- [Accueil](%s/)
- [English home](%s/en/): Electric vehicle tests in Quebec: real-world consumption, charging and winter range.
- [À propos](%s/a-propos/) : Alexandre Gosselin et Gabriel Cyr, ingénieurs mécaniques, cofondateurs.
- [About](%s/en/about/): Alexandre Gosselin and Gabriel Cyr, mechanical engineers and co-founders.
- [Blogue](%s/blog/) : articles sur les véhicules électriques au Québec.
- [Blog](%s/en/blog/)
- [Flux RSS du blogue](%s/feed.xml)
- [Blog RSS feed](%s/en/feed.xml)
- [Confidentialité](%s/confidentialite/)
- [Privacy](%s/en/privacy/)
- [Tableau de bord énergétique](%s) : la production et la demande d’électricité au Canada, en direct.
- [YouTube](%s)
- [Balado](%s)
- [Instagram](https://www.instagram.com/plusdemillage/)
- [X](https://x.com/charlesalexg)

## Articles (français)

%s

## Articles (English)

%s

## Fiches d'essai (français)

Une fiche par essai du tableau. Les chiffres sont ceux du fichier de résultats.

%s

## Run pages (English)

One page per run in the results table. The figures are those of the results file.

%s
""" % (EMAIL, SAME_AS_ALEX[0], SAME_AS_ALEX[1], SAME_AS_ALEX[2], SAME_AS_ALEX[3],
       SITE, SITE, SIMULATEUR, SITE, SITE, SITE, SITE, SITE, SITE, SITE, SITE,
       SITE, SITE, SITE, SITE, SITE, SITE, SITE, SITE, TABLEAU_BORD, SAME_AS[0], BALADO, fr, en, fiches_fr, fiches_en)
    (ROOT / "llms.txt").write_text(texte, encoding="utf-8")


def ecrire_redirections():
    """Pages stub (meta refresh, lien visible, canonical), sur le modèle de /post/."""
    for dossier, destination in REDIRECTIONS_WIX:
        canon = SITE + destination
        page = (
            "<!doctype html>\n"
            '<html lang="fr-CA">\n'
            "<head>\n"
            '<meta charset="utf-8">\n'
            "<title>Redirection | Plus de Millage</title>\n"
            '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
            '<link rel="canonical" href="%s">\n'
            '<meta http-equiv="refresh" content="0; url=%s">\n'
            '<script>location.replace("%s");</script>\n'
            "</head>\n"
            '<body><p>Cette page a déménagé : <a href="%s">cliquez ici</a>.</p></body>\n'
            "</html>\n"
        ) % (esc(canon), esc(destination), destination, esc(destination))
        chemin = ROOT / dossier
        chemin.mkdir(parents=True, exist_ok=True)
        (chemin / "index.html").write_text(page, encoding="utf-8")


def ecrire_favicon(html_source):
    import base64
    import struct
    m = re.search(r'rel="icon" type="image/png" href="data:image/png;base64,([^"]+)"', html_source)
    if not m:
        sys.exit("Icône PNG introuvable dans index.html : favicon.ico non généré")
    png = base64.b64decode(m.group(1))
    if png[:8] != b"\x89PNG\r\n\x1a\n":
        sys.exit("L'icône du site n'est pas un PNG valide")
    largeur = int.from_bytes(png[16:20], "big")
    hauteur = int.from_bytes(png[20:24], "big")
    entree = struct.pack("<BBBBHHII", largeur if largeur < 256 else 0, hauteur if hauteur < 256 else 0,
                         0, 0, 1, 32, len(png), 22)
    entete = struct.pack("<HHH", 0, 1, 1)
    (ROOT / "favicon.ico").write_bytes(entete + entree + png)


# ---------------------------------------------------------------- méthodologie du Défi 500 km et flux RSS
SLUG_ORIGINE = "1000-km-challenge-bjorn-nyland"
SLUG_SIMULATEUR = "simulateur-defi-500-km"
IMAGE_EMBLEME = {
    "fr": {"url": SITE + "/img/blog/defi-500-km-embleme.jpg",
           "alt": "Emblème du Défi 500 km aux couleurs du Québec : LaSalle ⇄ Lévis"},
    "en": {"url": SITE + "/img/blog/defi-500-km-embleme.jpg",
           "alt": "500 km Challenge emblem in Quebec colours: LaSalle ⇄ Lévis"},
}
# Chaque phrase reprend un fait déjà publié (articles, résultats, confidentialité)
# ou un fait vérifié fourni pour cette page. Aucun chiffre ajouté en dehors de ces sources.
# Validation du simulateur (2026-12-29) : les 25 essais du tableau faits sur le trajet A-20 (sans la Fiat 500e hors série),
# relancés dans simulateur/sim.js avec la version RNCan, la batterie et la température du tableau officiel, sans vent.
# Script : EV Range Magic/tests/defi500.js (local). À relancer si le modèle ou les données de véhicules changent.
# Consommation : écart moyen +1,1 %, écart absolu moyen 5,8 %, médiane 3,5 %, 19 essais sur 25 à moins de 10 %, pire cas +20 % (LEAF SV+ 2026).
# Temps total : 5,7 min d'écart absolu moyen, chronomètre arrêté à 500 km comme au Défi (9,5 min avant, quand le simulateur comptait les 509 km). Le +0,4 % publié avant venait de versions RNCan mal associées dans le test.
SIM_CALIBRE = {
    "fr": "Le simulateur est calibré sur les essais réels du Défi 500 km. Relancé sur les 25 essais faits sur le trajet A-20, il prévoit la consommation avec un écart moyen de +1,1 % et un écart absolu moyen de 5,8 % (19 essais sur 25 à moins de 10 %), et le temps total à environ 6 minutes près en moyenne.",
    "en": "The simulator is calibrated on the real trials in Plus de Millage's 500 km Challenge. Rerun on the 25 trials driven on the Highway 20 route, it predicts consumption with an average deviation of +1.1% and a mean absolute deviation of 5.8% (19 trials out of 25 within 10%), and the total time within about 6 minutes on average.",
}
SIM_CALIBRE_COURT = {
    "fr": "25 essais réels ; consommation : écart moyen +1,1 %, écart absolu moyen 5,8 % ; temps total : environ 6 min d'écart en moyenne",
    "en": "25 real trials; consumption: average deviation +1.1%, mean absolute deviation 5.8%; total time: about 6 min off on average",
}
TEXTES_METHODE = {
    "fr": {
        "h1": "Méthodologie du Défi 500 km",
        "desc": "Comment Plus de Millage réalise le Défi 500 km : aller-retour LaSalle–Lévis, temps total, et un simulateur calibré sur les essais réels.",
        "ouverture": "Le Défi 500 km est l'essai routier que Plus de Millage réalise toujours de la même façon. Cette page rassemble ce que le site documente déjà : le trajet, la façon de compter le temps, le tableau des résultats et le Simulateur Défi 500 km.",
        "h_trajet": "Le trajet",
        "trajet_1": "Le départ se fait tôt le matin à LaSalle. On emprunte l'autoroute 20 jusqu'à la tête des ponts, à Lévis, avant de revenir vers Montréal. C'est un aller-retour au Québec, dans des conditions réelles.",
        "trajet_2": "Le format publié avec le simulateur, et dans l'article sur l'origine du défi, précise le rythme : un aller-retour entre LaSalle et Lévis à 110 km/h sur l'autoroute, avec les bornes du Québec et notre climat.",
        "trajet_3": "Le chronomètre s'arrête au jalon des 500 km. Les pauses sont retranchées du temps total. Le temps total comprend la conduite et les recharges. Cette méthode constante permet de comparer les véhicules électriques entre eux sur un même trajet.",
        "col_repere": "Repère",
        "col_valeur": "Ce qui est publié",
        "reperes": [
            ("Trajet", "Aller-retour LaSalle–Lévis, par l'autoroute 20, dans des conditions réelles"),
            ("Vitesse du format publié", "110 km/h sur l'autoroute"),
            ("Fin du chronomètre", "Jalon des 500 km"),
            ("Temps total", "Conduite et recharges ; les pauses sont retranchées"),
            ("Validation du simulateur", SIM_CALIBRE_COURT["fr"]),
        ],
        "h_origine": "D'où vient ce format",
        "origine_1": "Le Défi 500 km est une adaptation québécoise du 1000 km Challenge du Norvégien Bjørn Nyland. Dans son test, un véhicule doit parcourir 1 000 km le plus vite possible. Le résultat additionne le temps de conduite et le temps passé aux bornes de recharge. Un seul chiffre réunit donc l'autonomie réelle, la vitesse de recharge et l'efficacité sur la route.",
        "origine_2": "Le récit de cette filiation est dans l'article %s.",
        "lien_origine": "Le 1000 km Challenge de Bjørn Nyland : d'où vient notre Défi 500 km",
        "h_tableau": "Le tableau des résultats",
        "tableau_1": "Chaque véhicule testé est inscrit dans les %s, avec les mesures prises par Alex sur la route. Le tableau se met à jour à partir du fichier de résultats. Il est classé par temps total, du plus rapide au plus lent.",
        "lien_resultats": "résultats du Défi 500 km",
        "liste_resultats": "Résultats du Défi 500 km",
        "liste_donnees": "Mesures du Défi 500 km",
        "tableau_2": "Les colonnes affichées sont le véhicule (constructeur et modèle), la saison des pneus, le temps total, les recharges, le temps de recharge, la consommation (kWh/100 km), la température (°C), la vitesse moyenne (km/h), la vitesse moyenne avec recharge (km/h), la batterie (kWh), la puissance maximale de recharge (kW), le trajet et une note.",
        "tableau_3": "La température, la saison et le trajet varient d'un essai à l'autre : comparez avec prudence. S/O signifie non applicable, lorsqu'aucune recharge n'a été nécessaire.",
        "h_sim": "Le Simulateur Défi 500 km",
        "sim_1": "Le %s reprend cette formule pour estimer le trajet du véhicule de votre choix. Les réglages ci-dessous sont ceux décrits dans l'article %s. Ce sont les réglages du simulateur. Le déroulement de l'essai sur la route reste celui décrit plus haut : trajet, chronomètre et temps total.",
        "lien_sim_outil": "Simulateur Défi 500 km",
        "lien_sim": "Simulateur Défi 500 km : de LaSalle à Lévis",
        "sim_vehicule": "Vous choisissez d'abord le véhicule : l'année, la marque, le modèle selon la version RNCan, l'autonomie RNCan, la batterie utilisable, la puissance maximale de recharge en courant continu, la présence d'une thermopompe, une architecture 800 V et des pneus d'hiver.",
        "sim_trajet": "Vous réglez ensuite le trajet : la date et l'heure de départ, la vitesse, le pourcentage de batterie au départ, la charge maximale, les réserves aux bornes et à l'arrivée, la puissance minimale des bornes, l'accès aux Superchargeurs Tesla, la priorité donnée au Circuit électrique, à Sprint, à Tesla et à Couche-Tard, ainsi que le préchauffage de la batterie avant la recharge.",
        "sim_meteo": "La météo peut suivre les prévisions Open-Meteo, jusqu'à 16 jours à l'avance ou pour une date passée, ou être saisie à la main.",
        "sim_prive": "Le simulateur ne demande aucun renseignement personnel. Pour estimer le trajet, il demande la météo à Open-Meteo à partir des coordonnées de l'itinéraire LaSalle–Lévis, pas des vôtres.",
        "sim_sources": "Les sources du modèle sont les cotes RNCan, un itinéraire établi avec OSRM et OpenStreetMap, les bornes rapides de RNCan et de l'AFDC ainsi que d'OpenStreetMap, et les coefficients Road Load de l'EPA pour les années 2012 à 2026.",
        "sim_valid": SIM_CALIBRE["fr"],
        "h_suite": "Pour aller plus loin",
        "lien_blog": "Blogue",
        "h_faq": "Questions fréquentes",
        "faq": [
            ("Qu'est-ce que le Défi 500 km ?",
             "Le Défi 500 km est un essai routier que Plus de Millage réalise toujours de la même façon, pour comparer des véhicules électriques sur un même trajet, dans des conditions réelles. C'est une adaptation québécoise du 1000 km Challenge de Bjørn Nyland : un aller-retour entre LaSalle et Lévis à 110 km/h sur l'autoroute, avec les bornes du Québec et notre climat."),
            ("Comment le temps total est-il calculé ?",
             "Le départ se fait tôt le matin à LaSalle. Le trajet emprunte l'autoroute 20 jusqu'à la tête des ponts, à Lévis, puis revient vers Montréal. Le chronomètre s'arrête au jalon des 500 km. Les pauses sont retranchées du temps total. Le temps total comprend la conduite et les recharges."),
            ("Qu'est-ce qui peut changer d'un essai à l'autre ?",
             "La méthode reste la même. La température, la saison et le trajet varient d'un essai à l'autre : comparez avec prudence. S/O signifie non applicable, lorsqu'aucune recharge n'a été nécessaire."),
            ("Comment le simulateur a-t-il été validé ?",
             "Le Simulateur Défi 500 km reprend la formule du Défi 500 km pour estimer le trajet du véhicule choisi. Il est en ligne à https://plusdemillage.com/simulateur/. " + SIM_CALIBRE["fr"]),
        ],
    },
    "en": {
        "h1": "500 km Challenge methodology",
        "desc": "How Plus de Millage runs the 500 km Challenge: a LaSalle–Lévis round trip, total time, and a simulator calibrated on the real trials.",
        "ouverture": "The 500 km Challenge is a road test we always run the same way. This page gathers what the site already documents: the route, how time is counted, the results table and the 500 km Challenge Simulator.",
        "h_trajet": "The route",
        "trajet_1": "We leave early in the morning from LaSalle, then take Highway 20 to the bridgehead in Lévis before heading back to Montreal. It is a round trip in Quebec, in real-world conditions.",
        "trajet_2": "The format published with the simulator, and in the article on where the challenge comes from, sets the pace: a round trip between LaSalle and Lévis at 110 km/h on the highway, with Quebec's chargers and our climate.",
        "trajet_3": "The clock stops at the 500 km mark, and breaks are subtracted from the total time. Total time includes driving and charging. This consistent method lets us compare electric vehicles with one another on the same route.",
        "col_repere": "Marker",
        "col_valeur": "What is published",
        "reperes": [
            ("Route", "LaSalle–Lévis round trip, on Highway 20, in real-world conditions"),
            ("Published format speed", "110 km/h on the highway"),
            ("When the clock stops", "The 500 km mark"),
            ("Total time", "Driving and charging; breaks are subtracted"),
            ("Simulator check", SIM_CALIBRE_COURT["en"]),
        ],
        "h_origine": "Where this format comes from",
        "origine_1": "The 500 km Challenge is a Quebec adaptation of Norwegian Bjørn Nyland's 1000 km Challenge. In his test, a vehicle must cover 1,000 km as quickly as possible. The result is the sum of the time spent driving and the time spent at charging stations. A single number therefore combines real-world range, charging speed and efficiency on the road.",
        "origine_2": "The full account of that lineage is in the article %s.",
        "lien_origine": "Bjørn Nyland's 1000 km Challenge: where our 500 km Challenge comes from",
        "h_tableau": "The results table",
        "tableau_1": "Every vehicle tested is listed in the %s, with the readings Alex took on the road. The table updates from our results file. It is ranked by total time, fastest to slowest.",
        "lien_resultats": "500 km Challenge results",
        "liste_resultats": "500 km Challenge results",
        "tableau_2": "The columns shown are the vehicle (make and model), tire season, total time, charging stops, charging time, consumption (kWh/100 km), temperature (°C), average speed (km/h), average speed including charging (km/h), battery (kWh), peak charging power (kW), route and a note.",
        "tableau_3": "Temperature, season and route differ from one run to the next: compare with care. N/A means not applicable (no charging stop needed).",
        "h_sim": "The 500 km Challenge Simulator",
        "sim_1": "The %s reuses this formula to estimate the trip for the vehicle of your choice. The settings below are those described in the article %s. These are the simulator's settings. On the road, the run remains the route, the clock and the total time described above.",
        "lien_sim_outil": "500 km Challenge Simulator",
        "lien_sim": "500 km Challenge Simulator: from LaSalle to Lévis",
        "sim_vehicule": "You first choose the vehicle: the year, the make, the model according to the NRCan trim, the NRCan range, the usable battery, the maximum DC charging power, whether it has a heat pump, an 800 V architecture and winter tires.",
        "sim_trajet": "You then set up the trip: the departure date and time, the speed, the battery percentage at departure, the maximum charge, the reserves at chargers and at arrival, the minimum charger power, access to Tesla Superchargers, the priority given to the Circuit électrique, Sprint, Tesla and Couche-Tard, as well as battery preheating before charging.",
        "sim_meteo": "The weather can follow the Open-Meteo forecasts, up to 16 days ahead or for a past date, or be entered by hand.",
        "sim_prive": "The simulator asks for no personal information. To estimate the trip, it requests the weather from Open-Meteo using the coordinates of the LaSalle–Lévis route, not yours.",
        "sim_sources": "The model's sources are the NRCan ratings, a route built with OSRM and OpenStreetMap, the fast chargers from NRCan, the AFDC and OpenStreetMap, and the EPA's Road Load coefficients for the years 2012 to 2026.",
        "sim_valid": SIM_CALIBRE["en"],
        "h_suite": "Where to go next",
        "liste_donnees": "500 km Challenge measurements",
        "lien_blog": "Blog",
        "h_faq": "Frequently asked questions",
        "faq": [
            ("What is the 500 km Challenge?",
             "The 500 km Challenge is a road test we always run the same way, so we can compare electric vehicles on the same route, in real-world conditions. It is a Quebec adaptation of Bjørn Nyland's 1000 km Challenge: a round trip between LaSalle and Lévis at 110 km/h on the highway, with Quebec's chargers and our climate."),
            ("How is total time counted?",
             "We leave early in the morning from LaSalle, then take Highway 20 to the bridgehead in Lévis before heading back to Montreal. The clock stops at the 500 km mark, and breaks are subtracted from the total time. Total time includes driving and charging."),
            ("What can differ from one run to the next?",
             "The method stays the same. Temperature, season and route differ from one run to the next: compare with care. N/A means not applicable (no charging stop needed)."),
            ("How was the simulator checked?",
             "The 500 km Challenge Simulator reuses the formula of the 500 km Challenge to estimate the trip for the vehicle you choose. It is online at https://plusdemillage.com/simulateur/. " + SIM_CALIBRE["en"]),
        ],
    },
}


def lien_article(lang, articles_lang, slug, libelle):
    if any(a["slug"] == slug for a in articles_lang):
        base = "/en/blog/" if lang == "en" else "/blog/"
        return '<a href="%s%s/">%s</a>' % (base, esc(slug), esc(libelle))
    return esc(libelle)


def tableau_reperes(t):
    corps = "\n".join(
        '<tr><th scope="row">%s</th><td>%s</td></tr>' % (esc(a), esc(b)) for a, b in t["reperes"])
    return ('<table>\n<thead><tr><th scope="col">%s</th><th scope="col">%s</th></tr></thead>\n'
            '<tbody>\n%s\n</tbody>\n</table>' % (esc(t["col_repere"]), esc(t["col_valeur"]), corps))


def html_faq(faq):
    return "\n".join("<h3>%s</h3>\n<p>%s</p>" % (esc(q), esc(r)) for q, r in faq)


def contenu_methodologie(lang, articles_lang):
    t = TEXTES_METHODE[lang]
    accueil = "/en/" if lang == "en" else "/"
    resultats_href = "/en/results/" if lang == "en" else "/resultats/"
    donnees_href = "/en/data/" if lang == "en" else "/donnees/"
    blog_href = "/en/blog/" if lang == "en" else "/blog/"
    origine = lien_article(lang, articles_lang, SLUG_ORIGINE, t["lien_origine"])
    article_sim = lien_article(lang, articles_lang, SLUG_SIMULATEUR, t["lien_sim"])
    outil = '<a href="%s">%s</a>' % (esc(SIMULATEUR), esc(t["lien_sim_outil"]))
    page_resultats = '<a href="%s">%s</a>' % (resultats_href, esc(t["lien_resultats"]))
    faq = html_faq(t["faq"])
    return """<main>
  <article class="wrap article">
    <p><a href="%s">%s</a> · %s</p>
    <span class="eyebrow">%s · Plus de Millage</span>
    <h1>%s</h1>
    <p>%s</p>
    <h2 id="trajet">%s</h2>
    <p>%s</p>
    <p>%s</p>
    <p>%s</p>
    %s
    <h2 id="origine">%s</h2>
    <p>%s</p>
    <p>%s</p>
    <h2 id="tableau">%s</h2>
    <p>%s</p>
    <p>%s</p>
    <p>%s</p>
    <h2 id="simulateur">%s</h2>
    <p>%s</p>
    <p>%s</p>
    <p>%s</p>
    <p>%s</p>
    <p>%s</p>
    <p>%s</p>
    <p>%s</p>
    <h2 id="suite">%s</h2>
    <ul>
      <li><a href="%s">%s</a></li>
      <li><a href="%s">%s</a></li>
      <li><a href="%s">%s</a></li>
      <li><a href="%s">%s</a></li>
    </ul>
    <h2 id="faq">%s</h2>
    %s
  </article>
</main>""" % (
        accueil, esc(nom_accueil(lang)), esc(t["h1"]),
        esc(date_lang(DATE_METHODE, lang)),
        esc(t["h1"]),
        esc(t["ouverture"]),
        esc(t["h_trajet"]), esc(t["trajet_1"]), esc(t["trajet_2"]), esc(t["trajet_3"]),
        tableau_reperes(t),
        esc(t["h_origine"]), esc(t["origine_1"]), t["origine_2"] % origine,
        esc(t["h_tableau"]), t["tableau_1"] % page_resultats, esc(t["tableau_2"]), esc(t["tableau_3"]),
        esc(t["h_sim"]), t["sim_1"] % (outil, article_sim),
        esc(t["sim_vehicule"]), esc(t["sim_trajet"]), esc(t["sim_meteo"]), esc(t["sim_prive"]),
        esc(t["sim_sources"]), esc(t["sim_valid"]),
        esc(t["h_suite"]), resultats_href, esc(t["liste_resultats"]), donnees_href, esc(t["liste_donnees"]),
        blog_href, esc(t["lien_blog"]),
        esc(SIMULATEUR), esc(t["lien_sim_outil"]),
        esc(t["h_faq"]), faq,
    )


def graph_methodologie(lang, url, t):
    article = {
        "@type": "Article",
        "headline": t["h1"],
        "description": t["desc"],
        "datePublished": DATE_METHODE.isoformat(),
        "dateModified": DATE_METHODE.isoformat(),
        "inLanguage": "en" if lang == "en" else "fr-CA",
        "mainEntityOfPage": url,
        "url": url,
        "author": {"@id": ID_ORG},
        "publisher": {"@id": ID_ORG},
        "image": IMAGE_EMBLEME[lang]["url"],
    }
    faq = {
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}}
            for q, r in t["faq"]
        ],
    }
    return [
        article,
        organisation(lang),
        *personnes(lang),
        fil_ariane([(nom_accueil(lang), url_accueil(lang)), (t["h1"], url)]),
        faq,
    ]


def construire_methodologie(index_par_langue, articles):
    for lang, sortie, jumelle in (
        ("fr", "methodologie", "/en/methodology/"),
        ("en", "en/methodology", "/methodologie/"),
    ):
        t = TEXTES_METHODE[lang]
        moi = "/" + sortie + "/"
        url = SITE + moi
        profondeur = 1 + sortie.count("/") - (1 if lang == "en" else 0)
        page = gabarit_page(
            index_par_langue[lang], t["h1"] + " | Plus de Millage", t["desc"], lang, profondeur,
            contenu_methodologie(lang, articles[lang]), jumelle,
            alternates_paire("/methodologie/", "/en/methodology/"),
            url, graph_methodologie(lang, url, t), "article", IMAGE_EMBLEME[lang])
        dossier = ROOT / sortie
        dossier.mkdir(parents=True, exist_ok=True)
        (dossier / "index.html").write_text(page, encoding="utf-8")


def ecrire_flux(articles):
    """Flux RSS 2.0 du blogue, un par langue."""
    for lang, rel, blog in (("fr", "feed.xml", "/blog/"), ("en", "en/feed.xml", "/en/blog/")):
        titre = "Plus de Millage — Blog" if lang == "en" else "Plus de Millage — Blogue"
        url_flux = SITE + "/" + rel
        items, dates = [], []
        for a in articles[lang]:
            url = SITE + blog + a["slug"] + "/"
            desc = a["meta"].get("resume") or a["meta"]["titre"]
            dates.append(a["date"])
            items.append(
                "    <item>\n"
                "      <title>%s</title>\n"
                "      <link>%s</link>\n"
                '      <guid isPermaLink="true">%s</guid>\n'
                "      <pubDate>%s</pubDate>\n"
                "      <description>%s</description>\n"
                "    </item>" % (esc(a["meta"]["titre"]), esc(url), esc(url), date_rfc822(a["date"]), esc(desc)))
        dernier = max(dates) if dates else DATE_METHODE
        xml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
            "  <channel>\n"
            "    <title>%s</title>\n"
            "    <link>%s</link>\n"
            "    <description>%s</description>\n"
            "    <language>%s</language>\n"
            "    <lastBuildDate>%s</lastBuildDate>\n"
            '    <atom:link href="%s" rel="self" type="application/rss+xml"/>\n'
            "%s\n"
            "  </channel>\n"
            "</rss>\n"
        ) % (esc(titre), esc(SITE + blog), esc(UI[lang]["blog_desc"]),
             "en-CA" if lang == "en" else "fr-CA", date_rfc822(dernier), esc(url_flux), "\n".join(items))
        chemin = ROOT / rel
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text(xml, encoding="utf-8")


# ---------------------------------------------------------------- pages du blogue
def gabarit_page(index_html, titre, description, lang, profondeur, contenu, href_autre, alternates,
                 canon, graph, og_type="website", image=None):
    """index_html : page d'accueil de la langue (sert de gabarit : en-tête, pied de page, styles)."""
    racine = "../" * profondeur           # vers l'accueil de la langue
    entete = retirer_bloc_seo(index_html.split("<body>")[0])
    entete = re.sub(r"<title>.*?</title>", "<title>%s</title>" % esc(titre), entete, flags=re.S)
    entete = re.sub(r'<meta name="description" content=".*?">',
                    lambda m: '<meta name="description" content="%s">' % esc(description), entete)
    entete = poser_alternates(entete, alternates)
    haut = re.search(r"<header>.*?</header>", index_html, re.S).group(0)
    bas = re.search(r"<footer>.*?</footer>", index_html, re.S).group(0)
    accueil = "/en/" if lang == "en" else "/"

    def corriger(bloc):
        bloc = bloc.replace('href="#', 'href="%s#' % racine)
        bloc = bloc.replace('href="blog/"', 'href="%sblog/"' % racine)
        bloc = bloc.replace('class="logo" href="/"', 'class="logo" href="%s"' % accueil)
        bloc = bloc.replace('class="logo" href="/en/"', 'class="logo" href="%s"' % accueil)
        return poser_lien_langue(bloc, lang, href_autre)

    page = "%s<body>\n\n%s\n\n%s\n\n%s\n\n</body>\n</html>\n" % (
        entete, corriger(haut), contenu, bas)
    return poser_seo(page, lang, canon, og_type, graph, image, autre_langue=bool(alternates))


def integrer_videos(corps, lang="fr"):
    def remplacer(m):
        vid = youtube_id(m.group(1))
        if not vid:
            return m.group(0)
        return ('<div class="video-embed"><iframe src="https://www.youtube-nocookie.com/embed/%s" '
                'title="%s" loading="lazy" allowfullscreen '
                'allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"></iframe></div>'
                % (vid, UI[lang]["video_title"]))
    return re.sub(r"^\[[^\]]*\]\((https?://(?:www\.)?(?:youtube\.com|youtu\.be)/[^)\s]+)\)[ \t]*$", remplacer, corps, flags=re.M)


def oui(valeur):
    return (valeur or "").lower() in ("true", "oui", "1")


def page_article(a, index_html, lang, autre_existe):
    u = UI[lang]
    corps = markdown.markdown(integrer_videos(a["corps"], lang), extensions=["extra", "sane_lists"])
    notes = ""
    if oui(a["meta"].get("ia")):
        notes += '<p class="notice">%s</p>' % u["ia"]
    if lang == "en" and oui(a["meta"].get("traduit_par_ia")):
        notes += '<p class="notice">%s</p>' % u["trad"]
    contenu = (
        '<main>\n  <article class="wrap article">\n'
        '    <span class="eyebrow">%s · %s</span>\n'
        '    <h1>%s</h1>\n    %s\n'
        '    <p><a class="btn btn-line" href="../">%s</a></p>\n    %s\n'
        '  </article>\n</main>' % (
            date_lang(a["date"], lang), esc(a["meta"].get("auteur", "Plus de Millage")),
            esc(a["meta"]["titre"]), corps, u["back"], notes))
    chemin_fr, chemin_en = "/blog/%s/" % a["slug"], "/en/blog/%s/" % a["slug"]
    if autre_existe:
        href_autre = chemin_fr if lang == "en" else chemin_en
        alternates = alternates_paire(chemin_fr, chemin_en)
    else:
        href_autre = "/blog/" if lang == "en" else "/en/blog/"
        alternates = []
    url = SITE + (chemin_en if lang == "en" else chemin_fr)
    # titre_seo / description_seo : titre et meta description du document, distincts du h1 et des cartes.
    titre_doc = a["meta"].get("titre_seo") or (a["meta"]["titre"] + " | Plus de Millage")
    description_doc = a["meta"].get("description_seo") or a["meta"].get("resume", "")
    return gabarit_page(index_html, titre_doc, description_doc, lang, 2, contenu, href_autre, alternates,
                        url, graph_article(a, lang, url), "article", image_article(a))


def page_liste(articles, index_html, lang):
    u = UI[lang]
    racine_site = "../../" if lang == "en" else "../"
    if articles:
        cartes = "\n".join(carte_article(a, "", racine_site, lang) for a in articles)
        liste = '<div class="posts">\n%s\n      </div>' % cartes
    else:
        liste = '<p style="color:var(--muted)">%s</p>' % u["none"]
    contenu = (
        '<main>\n  <section>\n    <div class="wrap">\n'
        '      <div class="head"><div><span class="eyebrow">%s</span>'
        '<h1>%s</h1></div></div>\n      %s\n    </div>\n  </section>\n</main>' % (u["blog"], u["all"], liste))
    url = SITE + ("/en/blog/" if lang == "en" else "/blog/")
    return gabarit_page(index_html, u["blog_title"], u["blog_desc"], lang, 1, contenu,
                        "/blog/" if lang == "en" else "/en/blog/", alternates_paire("/blog/", "/en/blog/"),
                        url, graph_fil(lang, u["blog"], url))


def construire_blogue(lang, articles, slugs_autre, index_html):
    sortie = ROOT / ("en/blog" if lang == "en" else "blog")
    if sortie.exists():
        shutil.rmtree(sortie)  # dossier entièrement généré : on repart à neuf
    sortie.mkdir(parents=True)
    (sortie / "index.html").write_text(page_liste(articles, index_html, lang), encoding="utf-8")
    for a in articles:
        dossier = sortie / a["slug"]
        dossier.mkdir()
        (dossier / "index.html").write_text(
            page_article(a, index_html, lang, a["slug"] in slugs_autre), encoding="utf-8")


# ---------------------------------------------------------------- pages fixes
PAGES_FIXES = [  # (langue, source Markdown, dossier de sortie, adresse de la jumelle)
    ("fr", "pages/a-propos.md", "a-propos", "/en/about/"),
    ("en", "pages/en/about.md", "en/about", "/a-propos/"),
    ("fr", "pages/confidentialite.md", "confidentialite", "/en/privacy/"),
    ("en", "pages/en/privacy.md", "en/privacy", "/confidentialite/"),
]
# Titre du document, distinct du h1, pour la page À propos.
SEO_APROPOS = {
    "pages/a-propos.md": "À propos | Plus de Millage, essais de VÉ par deux ingénieurs",
    "pages/en/about.md": "About | Plus de Millage, EV tests by two engineers",
}


def graph_apropos(lang, url, titre, description):
    """Page À propos : l'organisation et ses deux cofondateurs, reliés par @id."""
    nom_fil = "About" if lang == "en" else "À propos"
    page = {
        "@type": "AboutPage",
        "@id": url + "#webpage",
        "url": url,
        "name": titre,
        "description": description,
        "inLanguage": "en" if lang == "en" else "fr-CA",
        "isPartOf": {"@id": url_accueil(lang) + "#website"},
        "about": {"@id": ID_ORG},
        "mainEntity": {"@id": ID_ORG},
        "publisher": {"@id": ID_ORG},
    }
    return [
        page,
        organisation(lang),
        *personnes(lang),
        fil_ariane([(nom_accueil(lang), url_accueil(lang)), (nom_fil, url)]),
    ]


def construire_pages_fixes(index_par_langue):
    for lang, source, sortie, jumelle in PAGES_FIXES:
        chemin = ROOT / source
        if not chemin.exists():
            continue
        p = lire_article(chemin)
        extensions = ["extra", "sane_lists"]
        if source in SEO_APROPOS:
            extensions.append("toc")  # ajoute un id aux intertitres (ancres des personnes)
        corps = markdown.markdown(p["corps"], extensions=extensions)
        notes = '<p class="notice">%s</p>' % UI[lang]["trad"].replace("article", "page") if oui(p["meta"].get("traduit_par_ia")) else ""
        contenu = ('<main>\n  <article class="wrap article">\n    <h1>%s</h1>\n    %s\n    %s\n  </article>\n</main>'
                   % (esc(p["meta"]["titre"]), notes, corps))
        moi = "/" + sortie + "/"
        alt = alternates_paire(moi, jumelle) if lang == "fr" else alternates_paire(jumelle, moi)
        url = SITE + moi
        if source in SEO_APROPOS:
            titre_doc = SEO_APROPOS[source]
            graph = graph_apropos(lang, url, p["meta"]["titre"], p["meta"].get("resume", ""))
        else:
            titre_doc = p["meta"]["titre"] + " | Plus de Millage"
            graph = graph_fil(lang, p["meta"]["titre"], url)
        page = gabarit_page(index_par_langue[lang], titre_doc,
                            p["meta"].get("resume", ""), lang, 1 + sortie.count("/") - (1 if lang == "en" else 0), contenu, jumelle, alt,
                            url, graph)
        dossier = ROOT / sortie
        dossier.mkdir(parents=True, exist_ok=True)
        (dossier / "index.html").write_text(page, encoding="utf-8")


# ---------------------------------------------------------------- résultats du Défi 500 km
def graph_resultats(lang, url, lignes):
    t = resultats.TEXTES[lang]
    base = SITE + resultats.base_fiches(lang)
    return [
        fil_ariane([(nom_accueil(lang), url_accueil(lang)), (t["titre"], url)]),
        {
            "@type": "ItemList",
            "name": t["titre"],
            "numberOfItems": len(lignes),
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": resultats.nom_vehicule(d),
                 "url": base + d["slug"] + "/"}
                for i, d in enumerate(lignes)
            ],
        },
    ]


def graph_fiche(lang, url, essai):
    t = resultats.TEXTES[lang]
    nom = resultats.nom_vehicule(essai)
    props = [{"@type": "PropertyValue", "name": libelle, "value": valeur}
             for libelle, valeur in resultats.mesures_affichees(essai, lang, avec_identite=False)]
    about = {
        "@type": "Car",
        "name": nom,
        "brand": {"@type": "Brand", "name": essai.get("constructeur", "")},
    }
    if props:
        about["additionalProperty"] = props
    video = resultats.url_video(essai)
    if video:
        about["sameAs"] = video
    index = SITE + resultats.base_fiches(lang)
    article = {
        "@type": "TechArticle",
        "headline": resultats.titre_fiche(essai, lang),
        "description": resultats.description_fiche(essai, lang),
        "inLanguage": "en" if lang == "en" else "fr-CA",
        "mainEntityOfPage": url,
        "url": url,
        "author": {"@id": ID_ORG},
        "publisher": {"@id": ID_ORG},
        "image": IMAGE_EMBLEME[lang]["url"],
        "about": about,
        "isPartOf": {"@type": "WebPage", "name": t["titre"], "url": index},
    }
    return [
        article,
        organisation(lang),
        *personnes(lang),
        fil_ariane([(nom_accueil(lang), url_accueil(lang)), (t["titre"], index), (nom, url)]),
    ]


def _nettoyer_fiches(dossier, slugs):
    if not dossier.is_dir():
        return
    for enfant in dossier.iterdir():
        if enfant.is_dir() and enfant.name not in slugs:
            shutil.rmtree(enfant)


def construire_resultats(index_par_langue, articles):
    tout = resultats.charger_tableau()
    if not tout:
        print("AVERTISSEMENT : aucune donnée de résultats ; page non générée")
        return []
    resultats.attribuer_slugs(tout)
    lignes = [d for d in tout if not d.get("hors_serie")]
    hors = [d for d in tout if d.get("hors_serie")]
    lignes.sort(key=lambda d: (d.get("minutes") is None, d.get("minutes") or 0))
    liens = {}
    for lang in ("fr", "en"):
        trouves = resultats.articles_pour(tout, articles[lang], lang)
        liens[lang] = resultats.completer_articles(tout, trouves, articles[lang], lang)
    lies = {d["slug"]: resultats.essais_lies(d, tout) for d in tout}
    for lang, sortie, jumelle in (("fr", "resultats", "/en/results/"), ("en", "en/results", "/resultats/")):
        t = resultats.TEXTES[lang]
        moi = "/" + sortie + "/"
        alt = alternates_paire(moi, jumelle) if lang == "fr" else alternates_paire(jumelle, moi)
        url = SITE + moi
        page = gabarit_page(index_par_langue[lang], t["titre"] + " | Plus de Millage", t["desc"], lang, 1,
                            resultats.contenu_page(lang, lignes, hors), jumelle, alt,
                            url, graph_resultats(lang, url, lignes))
        dossier = ROOT / sortie
        dossier.mkdir(parents=True, exist_ok=True)
        (dossier / "index.html").write_text(page, encoding="utf-8")
    slugs = {d["slug"] for d in tout}
    for lang, sortie in (("fr", "resultats"), ("en", "en/results")):
        dossier = ROOT / sortie
        _nettoyer_fiches(dossier, slugs)
        for d in tout:
            slug = d["slug"]
            chemin_fr = "/resultats/%s/" % slug
            chemin_en = "/en/results/%s/" % slug
            moi = chemin_en if lang == "en" else chemin_fr
            url = SITE + moi
            profondeur = 1 + (sortie + "/" + slug).count("/") - (1 if lang == "en" else 0)
            page = gabarit_page(
                index_par_langue[lang],
                resultats.titre_fiche(d, lang) + " | Plus de Millage",
                resultats.description_fiche(d, lang),
                lang, profondeur,
                resultats.contenu_fiche(lang, d, lies[slug], liens[lang][slug], SIMULATEUR),
                chemin_fr if lang == "en" else chemin_en,
                alternates_paire(chemin_fr, chemin_en),
                url, graph_fiche(lang, url, d), "article", IMAGE_EMBLEME[lang])
            cible = dossier / slug
            cible.mkdir(parents=True, exist_ok=True)
            (cible / "index.html").write_text(page, encoding="utf-8")
    n_articles = sum(1 for d in tout if liens["fr"].get(d["slug"]))
    print("Fiches : %d essai(s), %d avec un article de blogue correspondant" % (len(tout), n_articles))
    return tout


# ---------------------------------------------------------------- accueil anglais
def accueil_anglais(modele, videos, articles_en):
    """Construit l'accueil anglais : le gabarit français, avec les textes de i18n/accueil_en.json."""
    paires = charger_json("i18n/accueil_en.json")
    if not paires:
        sys.exit("i18n/accueil_en.json introuvable ou vide")
    texte = remplacer_bloc(modele, "VIDEOS", "")
    texte = remplacer_bloc(texte, "POSTS", "")
    texte = remplacer_bloc(texte, "BLOGNAV", "")
    for fr, en in paires:
        if fr not in texte:
            # Un texte français a changé : on ne bloque pas le site, ce passage reste en français
            print("AVERTISSEMENT : texte introuvable dans index.html, à mettre à jour dans i18n/accueil_en.json : %s" % fr[:80])
            continue
        texte = texte.replace(fr, en)
    texte = texte.replace("url('img/", "url('../img/")
    texte = texte.replace('class="logo" href="/"', 'class="logo" href="/en/"')
    texte = remplacer_bloc(texte, "VIDEOS", video_cards(videos, "en"))
    texte = remplacer_bloc(texte, "POSTS", section_accueil(articles_en, "en"))
    texte = remplacer_bloc(texte, "BLOGNAV", nav_blogue("en", articles_en))
    texte = poser_lien_langue(texte, "en", "/")
    entete, corps = texte.split("<body>", 1)
    texte = poser_alternates(entete, alternates_paire("/", "/en/")) + "<body>" + corps
    return poser_seo(texte, "en", SITE + "/en/", "website", graph_accueil("en", description_page(texte)))


# ---------------------------------------------------------------- polices locales et CSS partagé
ASSETS = ROOT / "assets"
FONTS_DIR = ASSETS / "fonts"
SITE_CSS = ASSETS / "site.css"
STYLE_CSS = ASSETS / "style.css"
FACES_CSS = FONTS_DIR / "faces.css"
# Titres et texte courant, visibles tout de suite. Les autres graisses arrivent avec la feuille.
POLICES_PRECHARGEES = ("anton-latin.woff2", "montserrat-latin.woff2")


def assembler_style():
    """Assemble /assets/style.css : @font-face locaux + CSS commun. Renvoie le hash court."""
    if not FACES_CSS.is_file():
        sys.exit("assets/fonts/faces.css introuvable")
    if not SITE_CSS.is_file():
        sys.exit("assets/site.css introuvable : le <style> commun doit être dans index.html au premier passage")
    faces = FACES_CSS.read_text(encoding="utf-8").strip()
    site = SITE_CSS.read_text(encoding="utf-8").strip()
    for nom in re.findall(r'url\("fonts/([^"]+)"\)', faces):
        if not (FONTS_DIR / nom).is_file():
            sys.exit("Police manquante : assets/fonts/%s" % nom)
    css = faces + "\n\n" + site + "\n"
    STYLE_CSS.parent.mkdir(parents=True, exist_ok=True)
    STYLE_CSS.write_text(css, encoding="utf-8")
    return hashlib.sha256(css.encode("utf-8")).hexdigest()[:10]


def liens_style(version):
    lignes = [
        '<link rel="preload" href="/assets/fonts/%s" as="font" type="font/woff2" crossorigin>' % nom
        for nom in POLICES_PRECHARGEES
    ]
    lignes.append('<link rel="stylesheet" href="/assets/style.css?v=%s">' % version)
    return "\n".join(lignes)


def retirer_polices_google(html_page):
    html_page = re.sub(r'\n?<link rel="preconnect" href="https://fonts\.googleapis\.com">', "", html_page)
    html_page = re.sub(r'\n?<link rel="preconnect" href="https://fonts\.gstatic\.com" crossorigin>', "", html_page)
    html_page = re.sub(r'\n?<link href="https://fonts\.googleapis\.com/[^"]+" rel="stylesheet">', "", html_page)
    html_page = re.sub(
        r'\n?<link rel="preload" href="/assets/fonts/[^"]+" as="font" type="font/woff2" crossorigin>',
        "", html_page)
    html_page = re.sub(r'\n?<link rel="stylesheet" href="/assets/style\.css\?v=[0-9a-f]+">', "", html_page)
    return html_page


def retirer_style_tete(html_page):
    """Retire le <style> du <head>. S'il contient le CSS commun du site, le renvoie."""
    head, sep, rest = html_page.partition("</head>")
    if not sep:
        sys.exit("Balise </head> introuvable")
    m = re.search(r"\n?<style>(.*?)</style>", head, re.S)
    css = None
    if m:
        contenu = m.group(1).strip() + "\n"
        if ".article" in contenu and "--display" in contenu:
            css = contenu
        head = head[:m.start()] + head[m.end():]
    return head + sep + rest, css


def brancher_feuille(html_page, liens):
    html_page = retirer_polices_google(html_page)
    html_page, css = retirer_style_tete(html_page)
    html_page = re.sub(r"\n*</head>", "\n" + liens + "\n</head>", html_page, count=1)
    return html_page, css


SCRIPT_CONSENTEMENT = '<script src="/assets/consent.js"></script>'


def poser_consentement(html_page):
    """Ajoute une seule fois le script de consentement, tout de suite après <head>.

    La balise Google n'est pas dans le HTML : assets/consent.js ne la charge
    qu'après un accord (Consent Mode v2, analytics_storage refusé par défaut).
    """
    if "/assets/consent.js" in html_page:
        return html_page
    if re.search(r"<head>\n", html_page, re.I):
        return re.sub(r"<head>\n", "<head>\n" + SCRIPT_CONSENTEMENT + "\n", html_page, count=1, flags=re.I)
    if re.search(r"<head>", html_page, re.I):
        return re.sub(r"<head>", "<head>\n" + SCRIPT_CONSENTEMENT, html_page, count=1, flags=re.I)
    return html_page


def assurer_consentement():
    """Pages hors gabarit (404, redirections) : le même script, une seule fois."""
    for chemin in ROOT.rglob("*.html"):
        texte = chemin.read_text(encoding="utf-8")
        nouveau = poser_consentement(texte)
        if nouveau != texte:
            chemin.write_text(nouveau, encoding="utf-8")


def mettre_a_jour_404(liens):
    chemin = ROOT / "404.html"
    if not chemin.is_file():
        return
    page, _ = brancher_feuille(chemin.read_text(encoding="utf-8"), liens)
    chemin.write_text(page, encoding="utf-8")


def poser_mention(html_page, lang):
    """Ajoute la mention en bas du <footer>, dans la langue de la page.

    Idempotent : un second passage retire la mention déjà écrite et la remet
    à l'identique, sous la rangée existante (droits et liens), sans y toucher.
    """
    html_page = re.sub(r'\n *<p class="foot-note wrap">.*?</p>', "", html_page, count=1, flags=re.S)
    if "</footer>" not in html_page:
        sys.exit("Pied de page introuvable : mention non ajoutée")
    mention = '  <p class="foot-note wrap">%s</p>\n' % esc(UI[lang]["disclaimer"])
    return html_page.replace("</footer>", mention + "</footer>", 1)


def preparer_styles(html_index):
    """Sort le CSS commun vers /assets/style.css et branche les polices locales.

    Le <style> de index.html reste la source au premier passage (il est copié dans
    assets/site.css). Les passages suivants relisent assets/site.css : le résultat
    est le même.
    """
    html_index = retirer_polices_google(html_index)
    html_index, css = retirer_style_tete(html_index)
    if css:
        ASSETS.mkdir(parents=True, exist_ok=True)
        SITE_CSS.write_text(css, encoding="utf-8")
    version = assembler_style()
    liens = liens_style(version)
    html_index = re.sub(r"\n*</head>", "\n" + liens + "\n</head>", html_index, count=1)
    mettre_a_jour_404(liens)
    return html_index


def lier_simulateur_anglais():
    """Sur les pages anglaises, les liens vers le simulateur ouvrent sa version anglaise (/simulateur/en/)."""
    motif = re.compile(r'href="https://plusdemillage\.com/simulateur/?"')
    for f in (ROOT / "en").rglob("*.html"):
        t = f.read_text(encoding="utf-8")
        n = motif.sub('href="https://plusdemillage.com/simulateur/en/"', t)
        if n != t:
            f.write_text(n, encoding="utf-8")


def construire_donnees(index_par_langue, articles):
    """Page citable des mesures du Défi 500 km, en français et en anglais."""
    import donnees_defi
    paquet = donnees_defi.preparer(articles)
    lignes = paquet["lignes"]
    for lang, sortie, jumelle, csv_nom in (
        ("fr", "donnees", "/en/data/", "defi-500-km.csv"),
        ("en", "en/data", "/donnees/", "500-km-challenge.csv"),
    ):
        moi = "/" + sortie + "/"
        url = SITE + moi
        csv_url = SITE + moi + csv_nom
        profondeur = 1 + sortie.count("/") - (1 if lang == "en" else 0)
        graph = [
            donnees_defi.noeud_dataset(lang, url, csv_url, ID_ORG),
            organisation(lang),
            *personnes(lang),
            fil_ariane([(nom_accueil(lang), url_accueil(lang)), (donnees_defi.titre(lang), url)]),
        ]
        page = gabarit_page(
            index_par_langue[lang],
            donnees_defi.titre(lang) + " | Plus de Millage",
            donnees_defi.description(lang),
            lang, profondeur,
            donnees_defi.contenu(lignes, lang),
            jumelle, alternates_paire("/donnees/", "/en/data/"),
            url, graph, "website", IMAGE_EMBLEME[lang])
        dossier = ROOT / sortie
        dossier.mkdir(parents=True, exist_ok=True)
        (dossier / "index.html").write_text(page, encoding="utf-8")
        (dossier / csv_nom).write_text(donnees_defi.csv_texte(lignes, lang), encoding="utf-8-sig")
    print("Données : %d essai(s), source %s" % (len(lignes), paquet["origine"]))
    return lignes


def verifier_jsonld():
    """Chaque JSON-LD doit s'analyser, et la page À propos doit nommer les deux cofondateurs."""
    motif = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
    n = 0
    for chemin in ROOT.rglob("*.html"):
        texte = chemin.read_text(encoding="utf-8")
        for bloc in motif.findall(texte):
            try:
                json.loads(bloc)
            except json.JSONDecodeError as err:
                sys.exit("JSON-LD illisible dans %s : %s" % (chemin.relative_to(ROOT), err))
            n += 1
    page = (ROOT / "a-propos" / "index.html").read_text(encoding="utf-8")
    debut = page.split("<main>", 1)[1].split("</main>", 1)[0][:900]
    for nom in ("Alexandre Gosselin", "Gabriel Cyr"):
        if nom not in debut:
            sys.exit("La page À propos ne nomme pas %s en haut de page" % nom)
    data = json.loads(motif.search(page).group(1))
    org = next(x for x in data["@graph"] if x.get("@id") == ID_ORG)
    ids = {f.get("@id") for f in org.get("founder", [])}
    if ids != {ID_ALEX, ID_GABRIEL}:
        sys.exit("Les fondateurs JSON-LD ne correspondent pas : %s" % ids)
    types = org["@type"] if isinstance(org["@type"], list) else [org["@type"]]
    if "NewsMediaOrganization" not in types:
        sys.exit("Type d'organisation inattendu : %s" % types)
    article = next((ROOT / "blog").glob("*/index.html"))
    graphe = json.loads(motif.search(article.read_text(encoding="utf-8")).group(1))["@graph"]
    presents = {x.get("@id") for x in graphe}
    for attendu in (ID_ORG, ID_ALEX, ID_GABRIEL):
        if attendu not in presents:
            sys.exit("L'article %s ne contient pas %s" % (article.name, attendu))
    page_donnees = (ROOT / "donnees" / "index.html").read_text(encoding="utf-8")
    graphe_donnees = json.loads(motif.search(page_donnees).group(1))["@graph"]
    jeu = next(x for x in graphe_donnees if x.get("@type") == "Dataset")
    if jeu.get("creator", {}).get("@id") != ID_ORG:
        sys.exit("Le jeu de données ne pointe pas vers l'organisation")
    if not jeu.get("variableMeasured"):
        sys.exit("Le jeu de données n'a pas de variableMeasured")
    print("JSON-LD : %d bloc(s) lisible(s) ; À propos, les articles et le jeu de données sont liés" % n)


def main():
    articles = {"fr": charger_articles("fr"), "en": charger_articles("en")}
    videos = videos_youtube()
    if videos is None:
        videos = json.loads((ROOT / "videos.json").read_text(encoding="utf-8"))

    # --- français
    modele = retirer_bloc_seo(INDEX.read_text(encoding="utf-8"))
    modele = preparer_styles(modele)
    modele = poser_consentement(modele)
    ecrire_favicon(modele)
    texte = remplacer_bloc(modele, "VIDEOS", video_cards(videos, "fr"))
    texte = remplacer_bloc(texte, "POSTS", section_accueil(articles["fr"], "fr"))
    texte = remplacer_bloc(texte, "BLOGNAV", nav_blogue("fr", articles["fr"]))
    texte = poser_lien_langue(texte, "fr", "/en/")
    entete, corps = texte.split("<body>", 1)
    texte = poser_alternates(entete, alternates_paire("/", "/en/")) + "<body>" + corps
    texte = poser_seo(texte, "fr", SITE + "/", "website", graph_accueil("fr", description_page(texte)))
    texte = poser_mention(texte, "fr")
    INDEX.write_text(texte, encoding="utf-8")
    slugs = {l: {a["slug"] for a in articles[l]} for l in articles}
    construire_blogue("fr", articles["fr"], slugs["en"], texte)

    # --- anglais
    (ROOT / "en").mkdir(exist_ok=True)
    accueil_en = poser_mention(accueil_anglais(modele, videos, articles["en"]), "en")
    (ROOT / "en" / "index.html").write_text(accueil_en, encoding="utf-8")
    construire_blogue("en", articles["en"], slugs["fr"], accueil_en)
    construire_pages_fixes({"fr": texte, "en": accueil_en})
    essais = construire_resultats({"fr": texte, "en": accueil_en}, articles)
    construire_methodologie({"fr": texte, "en": accueil_en}, articles)
    construire_donnees({"fr": texte, "en": accueil_en}, articles)
    ecrire_flux(articles)
    ecrire_robots()
    ecrire_sitemap(articles, essais)
    ecrire_llms(articles, essais)
    ecrire_redirections()
    lier_simulateur_anglais()
    assurer_consentement()
    verifier_jsonld()
    print("OK : %d article(s) en français, %d en anglais, %d fiche(s) d'essai, méthodologie et flux RSS"
          % (len(articles["fr"]), len(articles["en"]), len(essais)))


if __name__ == "__main__":
    main()
