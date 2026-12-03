#!/usr/bin/env python3
"""Reconstruit le site Plus de Millage.

- Cartes vidéo de l'accueil : les dernières vidéos de la chaîne YouTube (secours : videos.json)
- Blogue : un fichier Markdown par article dans posts/, publié dans blog/
- Version anglaise : posts/en/ (mêmes noms de fichiers), i18n/accueil_en.json (textes de l'accueil)
  et i18n/videos_en.json (titres de vidéos), publiées dans en/
- Fil « Derniers articles » de l'accueil et lien « Blogue » du menu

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


# ---------------------------------------------------------------- pages du blogue
def gabarit_page(index_html, titre, description, lang, profondeur, contenu, href_autre, alternates):
    """index_html : page d'accueil de la langue (sert de gabarit : en-tête, pied de page, styles)."""
    racine = "../" * profondeur           # vers l'accueil de la langue
    entete = index_html.split("<body>")[0]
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

    return "%s<body>\n\n%s\n\n%s\n\n%s\n\n</body>\n</html>\n" % (
        entete, corriger(haut), contenu, bas)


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
    autre = ("fr" if lang == "en" else "en")
    if autre_existe:
        href_autre = chemin_fr if lang == "en" else chemin_en
        alternates = alternates_paire(chemin_fr, chemin_en)
    else:
        href_autre = "/blog/" if lang == "en" else "/en/blog/"
        alternates = []
    return gabarit_page(index_html, a["meta"]["titre"] + " | Plus de Millage",
                        a["meta"].get("resume", ""), lang, 2, contenu, href_autre, alternates)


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
        '<h2>%s</h2></div></div>\n      %s\n    </div>\n  </section>\n</main>' % (u["blog"], u["all"], liste))
    return gabarit_page(index_html, u["blog_title"], u["blog_desc"], lang, 1, contenu,
                        "/blog/" if lang == "en" else "/en/blog/", alternates_paire("/blog/", "/en/blog/"))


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
        page = gabarit_page(index_par_langue[lang], p["meta"]["titre"] + " | Plus de Millage",
                            p["meta"].get("resume", ""), lang, 1 + sortie.count("/") - (1 if lang == "en" else 0), contenu, jumelle, alt)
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
        page = gabarit_page(index_par_langue[lang], t["titre"] + " | Plus de Millage", t["desc"], lang, 1,
                            resultats.contenu_page(lang, lignes), jumelle, alt)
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
    return poser_alternates(entete, alternates_paire("/", "/en/")) + "<body>" + corps


def main():
    articles = {"fr": charger_articles("fr"), "en": charger_articles("en")}
    videos = videos_youtube()
    if videos is None:
        videos = json.loads((ROOT / "videos.json").read_text(encoding="utf-8"))

    # --- français
    modele = INDEX.read_text(encoding="utf-8")
    texte = remplacer_bloc(modele, "VIDEOS", video_cards(videos, "fr"))
    texte = remplacer_bloc(texte, "POSTS", section_accueil(articles["fr"], "fr"))
    texte = remplacer_bloc(texte, "BLOGNAV", '<a href="blog/">Blogue</a>' if articles["fr"] else "")
    texte = poser_lien_langue(texte, "fr", "/en/")
    entete, corps = texte.split("<body>", 1)
    texte = poser_alternates(entete, alternates_paire("/", "/en/")) + "<body>" + corps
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
    print("OK : %d article(s) en français, %d en anglais" % (len(articles["fr"]), len(articles["en"])))


if __name__ == "__main__":
    main()
