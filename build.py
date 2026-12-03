#!/usr/bin/env python3
"""Reconstruit le site Plus de Millage.

- Cartes vidéo de l'accueil : les dernières vidéos de la chaîne YouTube (secours : videos.json)
- Blogue : un fichier Markdown par article dans posts/, publié dans blog/
- Version anglaise : posts/en/ (mêmes noms de fichiers), i18n/accueil_en.json (textes de l'accueil)
  et i18n/videos_en.json (titres de vidéos), publiées dans en/
- Fil « Derniers articles » de l'accueil et lien « Blogue » du menu
- SEO : canonical, Open Graph, Twitter Card, JSON-LD, robots.txt, sitemap.xml, llms.txt, favicon.ico
- Redirections des anciennes adresses Wix encore vues dans Search Console

Usage : python build.py   (nécessite : pip install markdown)
Le script est sans danger à relancer : le résultat est toujours le même.
"""
import html
import json
import re
import shutil
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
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

# Textes de l'interface par langue (le contenu de l'accueil anglais vient de i18n/accueil_en.json)
UI = {
    "fr": {"blog": "Blogue", "latest": "Derniers articles", "all": "Tous les articles", "none": "Aucun article pour le moment.",
           "back": "← Tous les articles", "video": "Vidéo", "switch": "EN", "switch_label": "English version",
           "blog_title": "Blogue | Plus de Millage",
           "blog_desc": "Articles de Plus de Millage sur les véhicules électriques au Québec.",
           "ia": "Cet article a été rédigé avec l’aide de l’IA, puis relu et approuvé par l’équipe de Plus de Millage.",
           "trad": "", "video_title": "Vidéo YouTube", "prefix": ""},
    "en": {"blog": "Blog", "latest": "Latest articles", "all": "All articles", "none": "No articles yet.",
           "back": "← All articles", "video": "Video", "switch": "FR", "switch_label": "Version française",
           "blog_title": "Blog | Plus de Millage",
           "blog_desc": "Plus de Millage articles about electric vehicles in Quebec.",
           "ia": "This article was written with the help of AI, then reviewed and approved by the Plus de Millage team.",
           "trad": "This article was translated from French with the help of AI.",
           "video_title": "YouTube video", "prefix": "en/"},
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
            style += "--img:url('%s%s');" % (racine, esc(image))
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
        if FLAG in a["corps"] or FLAG in a["meta"].get("resume", ""):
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
        style += "--img:url('%s%s');" % (racine, esc(image))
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


# ---------------------------------------------------------------- SEO, sitemap, redirections
SEO_DEBUT = "<!-- SEO:START -->"
SEO_FIN = "<!-- SEO:END -->"
IMAGE_EQUIPE = "/img/equipe.webp"
IMAGE_EQUIPE_W = 698
IMAGE_EQUIPE_H = 524
SAME_AS = [
    "https://www.youtube.com/@PlusdeMillage",
    "https://www.instagram.com/plusdemillage/",
    "https://x.com/charlesalexg",
]
EMAIL = "info@plusdemillage.com"
SIMULATEUR = "https://simulateur.plusdemillage.com"
TABLEAU_BORD = "https://prodpdm-senc.github.io/Hydro_quebec_dashboard/"
BALADO = "https://www.youtube.com/playlist?list=PLGt8UUiVi4yVIH0jVKUwIOBLZZPzzdh5Z"

# Anciennes adresses Wix qui reçoivent encore des impressions dans Search Console.
# (dossier servi par GitHub Pages, destination sur le site actuel)
REDIRECTIONS_WIX = [
    ("contact", "/#contact"),
    ("a-propos", "/#a-propos"),
    ("à-propos", "/#a-propos"),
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


def organisation():
    return {
        "@type": "Organization",
        "@id": SITE + "/#organization",
        "name": "Plus de Millage",
        "url": SITE + "/",
        "email": EMAIL,
        "logo": SITE + "/favicon.ico",
        "sameAs": SAME_AS,
    }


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
                 "alt": "Alex and Gabriel" if lang == "en" else "Alex et Gabriel"}
    lignes = [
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
        organisation(),
        {
            "@type": "WebSite",
            "@id": url + "#website",
            "name": "Plus de Millage",
            "url": url,
            "inLanguage": "en" if lang == "en" else "fr-CA",
            "description": description,
            "publisher": {"@id": SITE + "/#organization"},
        },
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
        "author": {"@type": "Organization", "name": auteur, "url": SITE + "/"},
        "publisher": {"@type": "Organization", "name": "Plus de Millage", "url": SITE + "/"},
    }
    image = image_article(a)
    if image:
        noeud["image"] = image["url"]
    return [
        noeud,
        fil_ariane([(nom_accueil(lang), url_accueil(lang)), (nom_blog, blog), (a["meta"]["titre"], url)]),
    ]


def graph_fil(lang, nom, url):
    return [fil_ariane([(nom_accueil(lang), url_accueil(lang)), (nom, url)])]


def ecrire_robots():
    (ROOT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % SITE, encoding="utf-8")


def ecrire_sitemap(articles):
    entrees = [
        (SITE + "/", None),
        (SITE + "/en/", None),
        (SITE + "/blog/", None),
        (SITE + "/en/blog/", None),
        (SITE + "/resultats/", None),
        (SITE + "/en/results/", None),
        (SITE + "/confidentialite/", None),
        (SITE + "/en/privacy/", None),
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


def ecrire_llms(articles):
    def ligne(a, prefixe):
        return "- [%s](%s%s/) (%s) : %s" % (
            a["meta"]["titre"], SITE, prefixe + a["slug"], a["date"].isoformat(), a["meta"].get("resume", ""))
    fr = "\n".join(ligne(a, "/blog/") for a in articles["fr"])
    en = "\n".join(ligne(a, "/en/blog/") for a in articles["en"])
    texte = """# Plus de Millage

> Essais de véhicules électriques au Québec : consommation réelle, recharge et autonomie en hiver.

Alex et Gabriel, ingénieurs de métier, animent Plus de Millage depuis 2020. La chaîne est consacrée à l’automobile et surtout à la transition vers les véhicules électrifiés. Le site est en français (Québec), avec une version anglaise.

Contact : %s

## Défi 500 km

Un aller-retour LaSalle ⇄ Lévis. Un défi et un simulateur adaptés du 1000 km Challenge de Bjørn Nyland. Une seule question : votre véhicule y arrive-t-il?

- [Simulateur Défi 500 km](%s)
- [Résultats du Défi 500 km](%s/resultats/) : tous les véhicules testés, avec le temps total, les recharges, la consommation et les conditions de chaque essai.
- [500 km Challenge results](%s/en/results/)

## Pages

- [Accueil](%s/)
- [English home](%s/en/) : Electric vehicle tests in Quebec: real-world consumption, charging and winter range.
- [Blogue](%s/blog/) : articles sur les véhicules électriques au Québec.
- [Blog](%s/en/blog/)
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
""" % (EMAIL, SIMULATEUR, SITE, SITE, SITE, SITE, SITE, SITE, SITE, SITE, TABLEAU_BORD,
       SAME_AS[0], BALADO, fr, en)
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
        '    <h1>%s</h1>\n    %s\n    %s\n'
        '    <p><a class="btn btn-line" href="../">%s</a></p>\n'
        '  </article>\n</main>' % (
            date_lang(a["date"], lang), esc(a["meta"].get("auteur", "Plus de Millage")),
            esc(a["meta"]["titre"]), notes, corps, u["back"]))
    chemin_fr, chemin_en = "/blog/%s/" % a["slug"], "/en/blog/%s/" % a["slug"]
    if autre_existe:
        href_autre = chemin_fr if lang == "en" else chemin_en
        alternates = alternates_paire(chemin_fr, chemin_en)
    else:
        href_autre = "/blog/" if lang == "en" else "/en/blog/"
        alternates = []
    url = SITE + (chemin_en if lang == "en" else chemin_fr)
    return gabarit_page(index_html, a["meta"]["titre"] + " | Plus de Millage",
                        a["meta"].get("resume", ""), lang, 2, contenu, href_autre, alternates,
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
    ("fr", "pages/confidentialite.md", "confidentialite", "/en/privacy/"),
    ("en", "pages/en/privacy.md", "en/privacy", "/confidentialite/"),
]


def construire_pages_fixes(index_par_langue):
    for lang, source, sortie, jumelle in PAGES_FIXES:
        chemin = ROOT / source
        if not chemin.exists():
            continue
        p = lire_article(chemin)
        corps = markdown.markdown(p["corps"], extensions=["extra", "sane_lists"])
        notes = '<p class="notice">%s</p>' % UI[lang]["trad"].replace("article", "page") if oui(p["meta"].get("traduit_par_ia")) else ""
        contenu = ('<main>\n  <article class="wrap article">\n    <h1>%s</h1>\n    %s\n    %s\n  </article>\n</main>'
                   % (esc(p["meta"]["titre"]), notes, corps))
        moi = "/" + sortie + "/"
        alt = alternates_paire(moi, jumelle) if lang == "fr" else alternates_paire(jumelle, moi)
        url = SITE + moi
        page = gabarit_page(index_par_langue[lang], p["meta"]["titre"] + " | Plus de Millage",
                            p["meta"].get("resume", ""), lang, 1 + sortie.count("/") - (1 if lang == "en" else 0), contenu, jumelle, alt,
                            url, graph_fil(lang, p["meta"]["titre"], url))
        dossier = ROOT / sortie
        dossier.mkdir(parents=True, exist_ok=True)
        (dossier / "index.html").write_text(page, encoding="utf-8")


# ---------------------------------------------------------------- résultats du Défi 500 km
def construire_resultats(index_par_langue):
    lignes = resultats.charger_resultats()
    if not lignes:
        print("AVERTISSEMENT : aucune donnée de résultats ; page non générée")
        return
    for lang, sortie, jumelle in (("fr", "resultats", "/en/results/"), ("en", "en/results", "/resultats/")):
        t = resultats.TEXTES[lang]
        moi = "/" + sortie + "/"
        alt = alternates_paire(moi, jumelle) if lang == "fr" else alternates_paire(jumelle, moi)
        url = SITE + moi
        page = gabarit_page(index_par_langue[lang], t["titre"] + " | Plus de Millage", t["desc"], lang, 1,
                            resultats.contenu_page(lang, lignes), jumelle, alt,
                            url, graph_fil(lang, t["titre"], url))
        dossier = ROOT / sortie
        dossier.mkdir(parents=True, exist_ok=True)
        (dossier / "index.html").write_text(page, encoding="utf-8")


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
    texte = remplacer_bloc(texte, "BLOGNAV", '<a href="blog/">%s</a>' % UI["en"]["blog"] if articles_en else "")
    texte = poser_lien_langue(texte, "en", "/")
    entete, corps = texte.split("<body>", 1)
    texte = poser_alternates(entete, alternates_paire("/", "/en/")) + "<body>" + corps
    return poser_seo(texte, "en", SITE + "/en/", "website", graph_accueil("en", description_page(texte)))


def main():
    articles = {"fr": charger_articles("fr"), "en": charger_articles("en")}
    videos = videos_youtube()
    if videos is None:
        videos = json.loads((ROOT / "videos.json").read_text(encoding="utf-8"))

    # --- français
    modele = retirer_bloc_seo(INDEX.read_text(encoding="utf-8"))
    ecrire_favicon(modele)
    texte = remplacer_bloc(modele, "VIDEOS", video_cards(videos, "fr"))
    texte = remplacer_bloc(texte, "POSTS", section_accueil(articles["fr"], "fr"))
    texte = remplacer_bloc(texte, "BLOGNAV", '<a href="blog/">Blogue</a>' if articles["fr"] else "")
    texte = poser_lien_langue(texte, "fr", "/en/")
    entete, corps = texte.split("<body>", 1)
    texte = poser_alternates(entete, alternates_paire("/", "/en/")) + "<body>" + corps
    texte = poser_seo(texte, "fr", SITE + "/", "website", graph_accueil("fr", description_page(texte)))
    INDEX.write_text(texte, encoding="utf-8")
    slugs = {l: {a["slug"] for a in articles[l]} for l in articles}
    construire_blogue("fr", articles["fr"], slugs["en"], texte)

    # --- anglais
    (ROOT / "en").mkdir(exist_ok=True)
    accueil_en = accueil_anglais(modele, videos, articles["en"])
    (ROOT / "en" / "index.html").write_text(accueil_en, encoding="utf-8")
    construire_blogue("en", articles["en"], slugs["fr"], accueil_en)
    construire_pages_fixes({"fr": texte, "en": accueil_en})
    construire_resultats({"fr": texte, "en": accueil_en})
    ecrire_robots()
    ecrire_sitemap(articles)
    ecrire_llms(articles)
    ecrire_redirections()
    print("OK : %d article(s) en français, %d en anglais" % (len(articles["fr"]), len(articles["en"])))


if __name__ == "__main__":
    main()
