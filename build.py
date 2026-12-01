#!/usr/bin/env python3
"""Reconstruit le site Plus de Millage.

- Cartes vidéo de l'accueil : lues dans videos.json
- Blogue : un fichier Markdown par article dans posts/, publié dans blog/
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

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "index.html"
CHAINE = "https://www.youtube.com/@PlusdeMillage/videos"
FIL_YOUTUBE = "https://www.youtube.com/feeds/videos.xml?channel_id=UCa2FsBpzMkMDrsYoWxh0Y4g"
NB_VIDEOS = 4
FLAG = "[À VÉRIFIER]"
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre"]
# Fonds de secours des cartes vidéo (affichés si l'image ne charge pas)
GRADIENTS = [("#2b2b26", "#121210"), ("#17353a", "#0b1415"),
             ("#3a3314", "#14120a"), ("#26301f", "#0e120b")]


def esc(valeur):
    return html.escape(str(valeur), quote=True)


def date_fr(d):
    return "%d %s %d" % (d.day, MOIS[d.month - 1], d.year)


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
                           "type": date_fr(date.fromisoformat(e.find("a:published", ns).text[:10]))})
            if len(videos) == NB_VIDEOS:
                break
        return videos or None
    except Exception as err:
        print("YouTube indisponible (%s) : videos.json utilisé" % err)
        return None


def video_cards():
    videos = videos_youtube()
    if videos is None:
        videos = json.loads((ROOT / "videos.json").read_text(encoding="utf-8"))
    cartes = []
    for i, v in enumerate(videos):
        url = v.get("url") or CHAINE
        image = v.get("image")
        style = ""
        vid = youtube_id(url)
        if image:
            style += "--img:url('%s');" % esc(image)
        if vid:
            # Miniatures YouTube : HD si elle existe, sinon format moyen
            if not image:
                style += "--img:url('https://i.ytimg.com/vi/%s/maxresdefault.jpg');" % vid
            style += "--img2:url('https://i.ytimg.com/vi/%s/mqdefault.jpg');" % vid
        c1, c2 = GRADIENTS[i % len(GRADIENTS)]
        style += "--c1:%s;--c2:%s" % (c1, c2)
        resume = ('\n          <p>%s</p>' % esc(v["description"])) if v.get("description") else ""
        cartes.append(
            '        <a class="video" href="%s">\n'
            '          <div class="thumb" style="%s"><span class="play"></span></div>\n'
            '          <span class="tag">%s</span>\n'
            '          <h3>%s</h3>%s\n'
            '        </a>' % (esc(url), style, esc(v.get("type", "Vidéo")), esc(v.get("titre", "")), resume))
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


def charger_articles():
    articles = []
    for chemin in sorted((ROOT / "posts").glob("*.md")):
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


def carte_article(a, prefixe, racine):
    return ('        <a class="post" href="%s%s/">\n'
            '          <div class="thumb" style="%s"></div>\n'
            '          <span class="tag">%s</span>\n'
            '          <h3>%s</h3>\n'
            '          <p>%s</p>\n'
            '        </a>' % (prefixe, esc(a["slug"]), vignette_article(a, racine), date_fr(a["date"]),
                              esc(a["meta"]["titre"]), esc(a["meta"].get("resume", ""))))


def section_accueil(articles):
    if not articles:
        return ""
    cartes = "\n".join(carte_article(a, "blog/", "") for a in articles[:3])
    return ('  <section id="blogue" style="padding-top:0">\n'
            '    <div class="wrap">\n'
            '      <div class="head">\n'
            '        <div><span class="eyebrow">Blogue</span><h2>Derniers articles</h2></div>\n'
            '        <a class="btn btn-line" href="blog/">Tous les articles</a>\n'
            '      </div>\n'
            '      <div class="posts">\n%s\n      </div>\n'
            '    </div>\n'
            '  </section>' % cartes)


def remplacer_bloc(texte, nom, contenu):
    motif = re.compile(r"(<!--\s*%s:START\s*-->).*?(<!--\s*%s:END\s*-->)" % (nom, nom), re.S)
    if not motif.search(texte):
        sys.exit("Repère <!-- %s:START --> introuvable dans index.html" % nom)
    sep = "\n" if "\n" in contenu else ""
    return motif.sub(lambda m: m.group(1) + sep + contenu + sep + m.group(2), texte, count=1)


# ---------------------------------------------------------------- pages du blogue
def gabarit_page(index_html, titre, description, racine, contenu):
    entete = index_html.split("<body>")[0]
    entete = re.sub(r"<title>.*?</title>", "<title>%s</title>" % esc(titre), entete, flags=re.S)
    entete = re.sub(r'<meta name="description" content=".*?">',
                    lambda m: '<meta name="description" content="%s">' % esc(description), entete)
    haut = re.search(r"<header>.*?</header>", index_html, re.S).group(0)
    bas = re.search(r"<footer>.*?</footer>", index_html, re.S).group(0)

    def corriger(bloc):
        bloc = bloc.replace('href="#', 'href="%s#' % racine)
        bloc = bloc.replace('href="blog/"', 'href="%sblog/"' % racine)
        return bloc.replace('href="/"', 'href="%s"' % (racine or "./"))

    return "%s<body>\n\n%s\n\n%s\n\n%s\n\n</body>\n</html>\n" % (
        entete, corriger(haut), contenu, corriger(bas))


def integrer_videos(corps):
    def remplacer(m):
        vid = youtube_id(m.group(1))
        if not vid:
            return m.group(0)
        return ('<div class="video-embed"><iframe src="https://www.youtube-nocookie.com/embed/%s" '
                'title="Vidéo YouTube" loading="lazy" allowfullscreen '
                'allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"></iframe></div>' % vid)
    return re.sub(r"^\[[^\]]*\]\((https?://(?:www\.)?(?:youtube\.com|youtu\.be)/[^)\s]+)\)[ \t]*$", remplacer, corps, flags=re.M)


def page_article(a, index_html):
    corps = markdown.markdown(integrer_videos(a["corps"]), extensions=["extra", "sane_lists"])
    note = ""
    if a["meta"].get("ia", "").lower() in ("true", "oui", "1"):
        note = ('<p class="notice">Cet article a été rédigé avec l’aide de l’IA, '
                'puis relu et approuvé par l’équipe de Plus de Millage.</p>')
    contenu = (
        '<main>\n  <article class="wrap article">\n'
        '    <span class="eyebrow">%s · %s</span>\n'
        '    <h1>%s</h1>\n    %s\n    %s\n'
        '    <p><a class="btn btn-line" href="../">← Tous les articles</a></p>\n'
        '  </article>\n</main>' % (
            date_fr(a["date"]), esc(a["meta"].get("auteur", "Plus de Millage")),
            esc(a["meta"]["titre"]), note, corps))
    return gabarit_page(index_html, a["meta"]["titre"] + " | Plus de Millage",
                        a["meta"].get("resume", ""), "../../", contenu)


def page_liste(articles, index_html):
    if articles:
        cartes = "\n".join(carte_article(a, "", "../") for a in articles)
        liste = '<div class="posts">\n%s\n      </div>' % cartes
    else:
        liste = '<p style="color:var(--muted)">Aucun article pour le moment.</p>'
    contenu = (
        '<main>\n  <section>\n    <div class="wrap">\n'
        '      <div class="head"><div><span class="eyebrow">Blogue</span>'
        '<h2>Tous les articles</h2></div></div>\n      %s\n    </div>\n  </section>\n</main>' % liste)
    return gabarit_page(index_html, "Blogue | Plus de Millage",
                        "Articles de Plus de Millage sur les véhicules électriques au Québec.",
                        "../", contenu)


def construire_blogue(articles, index_html):
    sortie = ROOT / "blog"
    if sortie.exists():
        shutil.rmtree(sortie)  # dossier entièrement généré : on repart à neuf
    sortie.mkdir()
    (sortie / "index.html").write_text(page_liste(articles, index_html), encoding="utf-8")
    for a in articles:
        dossier = sortie / a["slug"]
        dossier.mkdir()
        (dossier / "index.html").write_text(page_article(a, index_html), encoding="utf-8")


def main():
    articles = charger_articles()
    texte = INDEX.read_text(encoding="utf-8")
    texte = remplacer_bloc(texte, "VIDEOS", video_cards())
    texte = remplacer_bloc(texte, "POSTS", section_accueil(articles))
    texte = remplacer_bloc(texte, "BLOGNAV", '<a href="blog/">Blogue</a>' if articles else "")
    INDEX.write_text(texte, encoding="utf-8")
    construire_blogue(articles, texte)
    print("OK : %d article(s) publié(s)" % len(articles))


if __name__ == "__main__":
    main()
