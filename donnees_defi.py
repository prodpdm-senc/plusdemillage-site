"""Page de données du Défi 500 km.

Source des essais : data/tableau-defi-500km.csv, la liste officielle fournie
par Alex (Tableau_defi_500km). Elle remplace le Google Sheet. La Fiat 500e
2025 est hors série et n'entre dans aucune moyenne. Un astérisque sur le
trajet est conservé tel quel.

Cotes Route et autonomie : fichier ouvert de RNCan
« Véhicules électriques à batterie 2012-2026 (2026-09-29) », colonne
« Route (kWh/100 km) » et colonne « Autonomie (km) ».
On n'associe un essai que si l'année et la version correspondent à une ou
plusieurs lignes du guide qui partagent la même cote Route. Si les autonomies
de ces lignes diffèrent, l'autonomie RNCan reste vide.

Capacité utile : seulement si une source la nomme utile ou nette. Sinon
l'autonomie PdM reste vide. La colonne de kilowattheures du fichier n'est pas
traitée comme une capacité utile.
"""
import csv
import io
import json
import re
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
from decimal import Decimal, ROUND_HALF_UP
from html import escape as esc
from pathlib import Path

import resultats

ROOT = Path(__file__).resolve().parent
SITE = "https://plusdemillage.com"
DATE_PAGE = "2026-12-10"
XLSX_URL = "https://docs.google.com/spreadsheets/d/%s/export?format=xlsx" % resultats.SHEET_ID
COPIE = ROOT / "data" / "defi-500-complet.json"
NRCAN_CSV = ROOT / "data" / "nrcan-vehicules-electriques-a-batterie-2012-2026.csv"
NRCAN_URL = "https://ouvert.canada.ca/data/fr/dataset/98f1a129-f628-4ce4-b24d-6f16bf24dd64"
NRCAN_TITRE = "Véhicules électriques à batterie 2012-2026 (2026-09-29)"
NRCAN_DATE = "2026-09-29"
# Nissan nomme cette valeur « Usage/Net Battery Capacity » pour les trois versions
# S+, SV+ et Platinum+ de la LEAF 2026. Le fichier d'essai inscrit aussi 75.
NISSAN_LEAF_URL = "https://www.nissanusa.com/vehicles/electric-cars/leaf/specs-trims.html"
SEUIL_FROID = Decimal("0")
SEUIL_DOUX = Decimal("15")
UN = Decimal("0.1")

# (constructeur, modèle) du fichier -> lignes du guide RNCan (année, marque, modèle).
# Plusieurs lignes sont acceptées seulement si leur cote Route est la même.
APPARIEMENTS = {
    ("Honda", "Prologue Touring 2024"): [
        ("2024", "Honda", "Prologue Touring AWD"),
    ],
    ("Nissan", "LEAF SV+ 2026"): [
        ("2026", "Nissan", "LEAF SV PLUS"),
    ],
    ("Kia", "EV9 Land AWD 2025"): [
        ("2025", "Kia", "EV9 Land AWD"),
    ],
    ("Kia", "EV9 GT-Line 2024"): [
        ("2024", "Kia", "EV9 Land AWD GT-Line"),
    ],
    ("Kia", "EV4 GT-Line 2026"): [
        ("2026", "Kia", "EV4 GT-Line"),
    ],
    ("Ford", "F150 Lightning Plat. 2024"): [
        ("2024", "Ford", "F-150 Lightning Platinum"),
    ],
    ("Ford", "Mach-e LR AWD 2024"): [
        ("2024", "Ford", "Mustang Mach-E Extended Range AWD"),
    ],
    ("Cadillac", "Optiq Sport 2025"): [
        ("2025", "Cadillac", "OPTIQ (11.5 kW Charger)"),
        ("2025", "Cadillac", "OPTIQ (19.2 kW Charger)"),
    ],
    ("Cadillac", "Vistiq Sport 2026"): [
        ("2026", "Cadillac", "VISTIQ (11.5 kW Charger)"),
        ("2026", "Cadillac", "VISTIQ (19.2 kW Charger)"),
    ],
    ("Chevrolet", "Bolt EUV 2023"): [
        ("2023", "Chevrolet", "Bolt EUV"),
    ],
    ("Chevrolet", "Silverado EV 4WT 2024"): [
        ("2024", "Chevrolet", "Silverado EV 4WT"),
    ],
    ("Hyundai", 'Ioniq6 RWD 2024 (18")'): [
        ("2024", "Hyundai", 'IONIQ 6 Long Range (18" Wheels)'),
    ],
    ("Hyundai", "Ioniq5 RWD 2024"): [
        ("2024", "Hyundai", "IONIQ 5 Long Range"),
    ],
    ("VW", "ID4 Pro S AWD 2024"): [
        ("2024", "Volkswagen", "ID.4 AWD Pro S"),
    ],
    ("Volvo", "C40 RWD 2024"): [
        ("2024", "Volvo", "C40 Recharge"),
    ],
    ("Polestar", "2 Single Motor 2022"): [
        ("2022", "Polestar", "2 Single Motor"),
    ],
    ("Polestar", "4 Dual Motor LR 2026"): [
        ("2026", "Polestar", "4 Long Range Dual Motor"),
    ],
    ("Toyota", "bZ4X LE 2RM 2023"): [
        ("2023", "Toyota", "bZ4X"),
    ],
    ("Tesla", "Model 3 RWD 2023"): [
        ("2023", "Tesla", "Model 3 RWD"),
    ],
    ("Tesla", "Model Y LR 2020"): [
        ("2020", "Tesla", "Model Y Long Range AWD"),
    ],
    ("Fiat", "500e 2025"): [
        ("2025", "FIAT", "500e"),
    ],
}

CAPACITE_UTILE = {
    ("Nissan", "LEAF SV+ 2026"): {
        "kwh": Decimal("75"),
        "source": "Nissan, caractéristiques de la LEAF 2026, « Usage/Net Battery Capacity », version SV+",
        "url": NISSAN_LEAF_URL,
    },
}

COLONNES_CSV = [
    ("constructeur", "Constructeur", "Make"),
    ("modele", "Modèle", "Model"),
    ("annee", "Année modèle", "Model year"),
    ("date", "Date de l'essai", "Test date"),
    ("trajet", "Trajet", "Route"),
    ("bloc", "Bloc", "Group"),
    ("saison", "Saison des pneus", "Tire season"),
    ("temp", "Température (°C)", "Temperature (°C)"),
    ("temp_min", "Minimum noté (°C)", "Noted minimum (°C)"),
    ("temps", "Temps normalisé", "Normalized time"),
    ("conso", "Consommation moyenne (kWh/100 km)", "Average consumption (kWh/100 km)"),
    ("conso_affichee", "Consommation affichée (kWh/100 km)", "Displayed consumption (kWh/100 km)"),
    ("ecart_affichee", "Écart avec la consommation affichée (%)", "Gap versus displayed consumption (%)"),
    ("cote_route", "Cote Route RNCan (kWh/100 km)", "NRCan highway rating (kWh/100 km)"),
    ("modele_rncan", "Modèle au guide RNCan", "NRCan guide model"),
    ("ecart_route", "Écart avec la cote Route (%)", "Gap versus highway rating (%)"),
    ("autonomie_rncan", "Autonomie RNCan (km)", "NRCan range (km)"),
    ("capacite_fichier", "Capacité inscrite au fichier (kWh)", "Capacity recorded in the file (kWh)"),
    ("capacite_utile", "Capacité utile citée (kWh)", "Cited usable capacity (kWh)"),
    ("source_utile", "Source de la capacité utile", "Usable capacity source"),
    ("autonomie_pdm", "Autonomie PdM (km)", "PdM range (km)"),
    ("recharges", "Recharges", "Charging stops"),
    ("pmax", "Puissance maximale de recharge (kW)", "Peak charging power (kW)"),
    ("note", "Note", "Note"),
    ("lien_article", "Article", "Article"),
    ("lien_video", "Vidéo", "Video"),
    ("lien_fiche", "Fiche", "Run page"),
]


def _q(valeur):
    return Decimal(valeur).quantize(UN, rounding=ROUND_HALF_UP)


def _num(valeur):
    texte = str(valeur).strip().replace(",", ".")
    if texte == "" or texte.upper() in ("S/O", "N/A"):
        return None
    try:
        return Decimal(texte)
    except Exception:
        return None


def _fmt(valeur):
    if valeur is None or valeur == "":
        return ""
    if not isinstance(valeur, Decimal):
        return str(valeur)
    if valeur == valeur.to_integral():
        return str(valeur.to_integral())
    return format(valeur.normalize(), "f")


def _fmt1(valeur):
    """Un chiffre après la virgule, pour les écarts et les moyennes."""
    if valeur is None:
        return ""
    return format(_q(valeur), "f")


def _fmt_lang(valeur, lang):
    texte = _fmt(valeur)
    if lang == "fr":
        texte = texte.replace(".", ",")
    return texte


def _signe(valeur, lang):
    if valeur is None:
        return ""
    texte = _fmt1(abs(valeur)).replace(".", ",") if lang == "fr" else _fmt1(abs(valeur))
    if valeur > 0:
        return "+" + texte
    if valeur < 0:
        return "-" + texte
    return texte


def _norm_temps(valeur):
    texte = str(valeur).strip()
    if texte in ("0", "0.0"):
        return "0h00"
    m = re.match(r"^(\d+)h(\d+)?$", texte)
    if m:
        return "%sh%02d" % (m.group(1), int(m.group(2) or 0))
    return texte


def _minutes(texte):
    m = re.match(r"^(\d+)h(\d+)$", texte or "")
    return int(m.group(1)) * 60 + int(m.group(2)) if m else None


def _temps_prose(texte):
    m = re.match(r"^(\d+)h(\d+)$", texte or "")
    if not m:
        return texte
    return "%s h %s" % (m.group(1), m.group(2))


def _annee(modele):
    trouves = re.findall(r"\b(?:19|20)\d{2}\b", modele or "")
    return trouves[0] if len(trouves) == 1 else ""


def _minimum_note(note):
    bas = (note or "").lower()
    if "minimale" not in bas and "minimum" not in bas:
        return None
    m = re.search(r"-?\d+(?:[.,]\d+)?", note)
    if not m:
        return None
    return Decimal(m.group(0).replace(",", "."))


def _joindre(noms, lang):
    noms = list(noms)
    if len(noms) == 1:
        return noms[0]
    lien = " et " if lang == "fr" else " and "
    if len(noms) == 2:
        return lien.join(noms)
    return ", ".join(noms[:-1]) + lien + noms[-1]


def _nom(ligne):
    return ("%s %s" % (ligne["constructeur"], ligne["modele"])).strip()


def _telecharger_xlsx():
    req = urllib.request.Request(XLSX_URL, headers={"User-Agent": "Mozilla/5.0 (build plusdemillage.com)"})
    with urllib.request.urlopen(req, timeout=40) as reponse:
        return reponse.read()


def _lignes_xlsx(blob):
    """Toutes les lignes de l'onglet Défi 500 km, masquées ou non."""
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    rel = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    paquet = "{http://schemas.openxmlformats.org/package/2006/relationships}"
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        chaines = []
        if "xl/sharedStrings.xml" in z.namelist():
            racine = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in racine.findall(ns + "si"):
                chaines.append("".join(t.text or "" for t in si.iter(ns + "t")))
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        liens = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        cible = {el.attrib["Id"]: el.attrib["Target"] for el in liens.findall(paquet + "Relationship")}
        chemin = None
        for feuille in wb.findall(ns + "sheets/" + ns + "sheet"):
            if feuille.attrib.get("name") == "Défi 500 km":
                rid = feuille.attrib.get(rel + "id")
                chemin = "xl/" + cible[rid].lstrip("/")
                if chemin.startswith("xl/xl/"):
                    chemin = chemin[3:]
                break
        if not chemin:
            raise ValueError("onglet Défi 500 km introuvable")
        feuille = ET.fromstring(z.read(chemin))
    lettres = {2: "constructeur", 3: "modele", 4: "saison", 5: "batterie", 6: "pmax",
               7: "recharges", 8: "temps_recharge", 9: "vmoy", 10: "vmoy_recharge",
               11: "conso", 12: "temps_total", 13: "temp", 14: "trajet", 15: "note"}

    def colonne(ref):
        nom = "".join(c for c in ref if c.isalpha())
        n = 0
        for c in nom:
            n = n * 26 + ord(c) - 64
        return n

    brut = {}
    for c in feuille.iter(ns + "c"):
        ref = c.attrib.get("r")
        if not ref:
            continue
        n = colonne(ref)
        if n not in lettres:
            continue
        row = int("".join(ch for ch in ref if ch.isdigit()))
        v = c.find(ns + "v")
        if v is None or v.text is None:
            continue
        valeur = chaines[int(v.text)] if c.attrib.get("t") == "s" else v.text
        brut.setdefault(row, {})[lettres[n]] = valeur
    masquees = set()
    for row in feuille.findall(ns + "sheetData/" + ns + "row"):
        if row.attrib.get("hidden") == "1":
            masquees.add(int(row.attrib["r"]))
    sortie = []
    for row in sorted(brut):
        if row < 3:
            continue
        d = {cle: str(brut[row].get(cle, "")).strip() for cle in lettres.values()}
        if not d["modele"]:
            continue
        d["masquee"] = row in masquees
        d["ligne"] = row
        sortie.append(d)
    if len(sortie) < 30:
        raise ValueError("fichier trop court : %d lignes" % len(sortie))
    return sortie


def charger_brut():
    try:
        lignes = _lignes_xlsx(_telecharger_xlsx())
        COPIE.parent.mkdir(exist_ok=True)
        COPIE.write_text(json.dumps(lignes, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return lignes, "xlsx"
    except Exception as e:  # noqa: BLE001
        print("AVERTISSEMENT : classeur injoignable (%s) ; copie locale utilisée" % e)
        if not COPIE.exists():
            raise
        return json.loads(COPIE.read_text(encoding="utf-8")), "copie"


def charger_nrcan():
    if not NRCAN_CSV.exists():
        raise FileNotFoundError(NRCAN_CSV)
    texte = NRCAN_CSV.read_text(encoding="utf-8-sig")
    index = {}
    for row in csv.DictReader(io.StringIO(texte)):
        cle = (row["Année modèle"].strip(), row["Marque"].strip(), row["Modèle"].strip())
        index[cle] = {
            "route": _num(row["Route (kWh/100 km)"]),
            "autonomie": _num(row["Autonomie (km)"]),
            "nom": row["Modèle"].strip(),
        }
    return index


def _associer(ligne, guide):
    cle = (ligne["constructeur"], ligne["modele"])
    voulu = APPARIEMENTS.get(cle)
    if not voulu:
        return None
    trouves = []
    for annee, marque, modele in voulu:
        row = guide.get((annee, marque, modele))
        if row is None or row["route"] is None:
            raise ValueError("ligne RNCan introuvable : %s %s %s" % (annee, marque, modele))
        trouves.append(row)
    routes = {r["route"] for r in trouves}
    if len(routes) != 1:
        return None
    autonomies = {r["autonomie"] for r in trouves}
    autonomie = next(iter(autonomies)) if len(autonomies) == 1 else None
    return {
        "route": next(iter(routes)),
        "autonomie": autonomie,
        "noms": [r["nom"] for r in trouves],
        "autonomies_distinctes": sorted(autonomies, key=lambda x: (x is None, x)) if len(autonomies) > 1 else [],
    }


def _conso_exacte(texte):
    """Une consommation marquée approximative (≈) ne sert à aucun calcul."""
    if not re.fullmatch(r"-?\d+(?:\.\d+)?", (texte or "").strip()):
        return None
    return Decimal(texte.strip())


def enrichir(brut, guide, articles):
    liens = {}
    for lang in ("fr", "en"):
        trouves = resultats.articles_pour(brut, articles[lang], lang)
        liens[lang] = resultats.completer_articles(brut, trouves, articles[lang], lang)
    videos = {}
    for lang, liste in (("fr", articles["fr"]), ("en", articles["en"])):
        for essai in brut:
            for article in liens[lang].get(essai.get("slug"), []):
                source = next(a for a in liste if a["slug"] == article["slug"])
                m = re.search(r"https?://(?:www\.)?(?:youtube\.com/watch\?[^\s]*v=[\w-]+|youtu\.be/[\w-]+)", source.get("corps") or "")
                if m:
                    videos[(lang, essai["slug"])] = m.group(0)
    lignes = []
    for d in brut:
        conso = _conso_exacte(d["conso"])
        temp = _num(d["temp"])
        assoc = _associer(d, guide)
        utile = CAPACITE_UTILE.get((d["constructeur"], d["modele"]))
        # Pas d'écart à partir d'une consommation approximative, même si le guide a une ligne.
        if d.get("hors_serie"):
            assoc_calcul = None
        else:
            assoc_calcul = assoc
        ecart_route = _q((conso - assoc_calcul["route"]) / assoc_calcul["route"] * 100) if assoc_calcul and conso is not None else None
        autonomie_pdm = None
        if utile and conso is not None and conso != 0 and not d.get("hors_serie"):
            autonomie_pdm = _q(utile["kwh"] / conso * 100)
        slug = d.get("slug") or ""
        articles_fr = liens["fr"].get(slug, []) if slug else []
        ligne = {
            "constructeur": d["constructeur"],
            "modele": d["modele"],
            "annee": _annee(d["modele"]),
            "date": "",
            "trajet": d["trajet"],
            "bloc": d["bloc"],
            "hors_serie": bool(d.get("hors_serie")),
            "saison": d["saison"],
            "temp": _fmt(temp) if temp is not None else "",
            "temp_d": temp,
            "temp_min": "",
            "temps": d["temps_total"],
            "minutes": d.get("minutes"),
            "conso": d["conso"],
            "conso_d": conso,
            "conso_affichee": "",
            "ecart_affichee": "",
            "cote_route": _fmt(assoc["route"]) if assoc and not d.get("hors_serie") else "",
            "cote_route_d": assoc["route"] if assoc and not d.get("hors_serie") else None,
            "modele_rncan": " ; ".join(assoc["noms"]) if assoc and not d.get("hors_serie") else "",
            "ecart_route": _fmt1(ecart_route) if ecart_route is not None else "",
            "ecart_route_d": ecart_route,
            "autonomie_rncan": _fmt(assoc["autonomie"]) if assoc and not d.get("hors_serie") and assoc["autonomie"] is not None else "",
            "autonomies_distinctes": [_fmt(v) for v in assoc["autonomies_distinctes"]] if assoc and not d.get("hors_serie") else [],
            "capacite_fichier": _fmt(_num(d["batterie"])) if _num(d["batterie"]) is not None else "",
            "capacite_utile": _fmt(utile["kwh"]) if utile and not d.get("hors_serie") else "",
            "source_utile": utile["source"] if utile and not d.get("hors_serie") else "",
            "url_utile": utile["url"] if utile and not d.get("hors_serie") else "",
            "autonomie_pdm": _fmt(autonomie_pdm) if autonomie_pdm is not None else "",
            "autonomie_pdm_d": autonomie_pdm,
            "recharges": d["recharges"],
            "pmax": d["pmax"],
            "temps_recharge": d["temps_recharge"],
            "note": d["note"],
            "lien_article": articles_fr[0]["href"] if articles_fr else "",
            "titre_article": articles_fr[0]["titre"] if articles_fr else "",
            "lien_video": videos.get(("fr", slug), ""),
            "lien_fiche": ("/resultats/%s/" % slug) if slug else "",
            "slug": slug,
        }
        lignes.append(ligne)
    return lignes


def _fiches_visibles(brut):
    """Slugs des lignes déjà publiées dans /resultats/, pour ne pas inventer de fiche."""
    visibles = [d for d in brut if not d["masquee"]]
    visibles.sort(key=lambda d: (_minutes(_norm_temps(d["temps_total"])) is None, _minutes(_norm_temps(d["temps_total"])) or 0))
    copies = []
    for d in visibles:
        copies.append({
            "constructeur": d["constructeur"],
            "modele": d["modele"],
            "saison": d["saison"],
            "temps_total": _norm_temps(d["temps_total"]),
            "trajet": d["trajet"],
        })
    resultats.attribuer_slugs(copies)
    return {(d["constructeur"], d["modele"], d["temps_total"], d["trajet"]): d for d in copies}


def _moyenne(valeurs):
    if not valeurs:
        return None
    return _q(sum(valeurs, Decimal(0)) / Decimal(len(valeurs)))


def _groupe(lignes, predicat):
    return [r for r in lignes if r["temp_d"] is not None and predicat(r["temp_d"]) and r["conso_d"] is not None]


def stats_trajet(lignes):
    consos = [r["conso_d"] for r in lignes if r["conso_d"] is not None]
    froids = _groupe(lignes, lambda t: t <= SEUIL_FROID)
    doux = _groupe(lignes, lambda t: t >= SEUIL_DOUX)
    milieux = [r for r in lignes if r["temp_d"] is not None and SEUIL_FROID < r["temp_d"] < SEUIL_DOUX]
    ecarts = [r["ecart_route_d"] for r in lignes if r["ecart_route_d"] is not None]
    temps = [r for r in lignes if r["minutes"] is not None]
    temperatures = [r for r in lignes if r["temp_d"] is not None]
    return {
        "n": len(lignes),
        "conso": _moyenne(consos),
        "n_conso": len(consos),
        "froid": _moyenne([r["conso_d"] for r in froids]),
        "n_froid": len(froids),
        "doux": _moyenne([r["conso_d"] for r in doux]),
        "n_doux": len(doux),
        "n_milieu": len(milieux),
        "ecart": _moyenne(ecarts),
        "n_ecart": len(ecarts),
        "ecarts": [r for r in lignes if r["ecart_route_d"] is not None],
        "temps_min": min(temps, key=lambda r: r["minutes"]) if temps else None,
        "temps_max": max(temps, key=lambda r: r["minutes"]) if temps else None,
        "temp_min": [r for r in temperatures if r["temp_d"] == min(x["temp_d"] for x in temperatures)] if temperatures else [],
        "temp_max": [r for r in temperatures if r["temp_d"] == max(x["temp_d"] for x in temperatures)] if temperatures else [],
    }


def verifier(lignes):
    if len(lignes) != 43:
        raise SystemExit("Nombre d'essais inattendu : %d" % len(lignes))
    if sum(1 for r in lignes if r["bloc"] == "A20 MTL-QC") != 25:
        raise SystemExit("La boucle A20 MTL-QC doit compter 25 essais")
    if sum(1 for r in lignes if r["bloc"] == "autres trajets") != 17:
        raise SystemExit("Les autres trajets doivent compter 17 essais")
    if sum(1 for r in lignes if r["hors_serie"]) != 1:
        raise SystemExit("Une seule ligne hors série est attendue")
    noms = {_nom(r) for r in lignes}
    for interdit in ("Niro EV 2019", "Model 3 LR 2018", "ID4 Pro S 2021", "ID.4 Pro S 2021"):
        if any(interdit in nom for nom in noms):
            raise SystemExit("Ligne exclue encore présente : %s" % interdit)
    par = {(r["constructeur"], r["modele"]): r for r in lignes}
    attendus = {
        ("Nissan", "LEAF SV+ 2026"): ("11.1", "339.4", "463", "-15", "22.1"),
        ("Ford", "F150 Lightning Plat. 2024"): ("17.7", "", "483", "0", "41.2"),
        ("Kia", "EV9 Land AWD 2025"): ("20.4", "", "451", "-17", "33.7"),
        ("Cadillac", "Optiq Sport 2025"): ("9.4", "", "486", "8", "24.4"),
        ("Cadillac", "Vistiq Sport 2026"): ("9.3", "", "", "2", "29.4"),
        ("Chevrolet", "Silverado EV 4WT 2024"): ("-3.4", "", "724", "8", "34.5"),
        ("Kia", "EV4 GT-Line 2026"): ("-15.1", "", "488", "10", "17.4"),
        ("Polestar", "4 Dual Motor LR 2026"): ("-4.6", "", "451", "3", "24.9"),
        ("Ford", "Mach-e LR AWD 2024"): ("7.6", "", "483", "9", "24"),
        ("Hyundai", "Ioniq5 RWD 2024"): ("19.8", "", "488", "3", "26"),
        ("Kia", "EV5 GT-Line 2RM 2027"): ("", "", "", "15", "20.8"),
        ("BMW", "iX3 50 Drive 21po 2027"): ("", "", "", "-6", "21.4"),
        ("Porsche", "Macan Électrique RWD 2025"): ("", "", "", "22", "18.5"),
        ("Toyota", "bZ XLE AWD 2026"): ("", "", "", "-12", "26.3"),
        ("Chevrolet", "Equinox EV 2RS FWD"): ("", "", "", "24", "23.3"),
    }
    for cle, (ecart, pdm, auton, temp, conso) in attendus.items():
        r = par[cle]
        obtenu = (r["ecart_route"], r["autonomie_pdm"], r["autonomie_rncan"], r["temp"], r["conso"])
        if obtenu != (ecart, pdm, auton, temp, conso):
            raise SystemExit("Contrôle %s : %s" % (cle, obtenu))
    if par[("Cadillac", "Vistiq Sport 2026")]["autonomies_distinctes"] != ["483", "491"]:
        raise SystemExit("Autonomies Vistiq inattendues")
    if par[("BMW", "i4 eDrive40 2025")]["temp"] != "-20" or par[("BMW", "i4 eDrive40 2025")]["temp_min"]:
        raise SystemExit("Température i4 inattendue")
    if par[("Chevrolet", "Blazer EV RS 2024")]["capacite_fichier"] != "94":
        raise SystemExit("Batterie Blazer inattendue")
    if par[("Polestar", "3 Dual Motor 2025")]["temp"] != "24":
        raise SystemExit("Température Polestar 3 inattendue")
    if par[("Hyundai", "Kona EV 2025")]["saison"] != "Hiver":
        raise SystemExit("Saison Kona inattendue")
    fiat = par[("Fiat", "500e 2025")]
    if not fiat["hors_serie"] or fiat["conso"] != "≈19" or fiat["conso_d"] is not None or fiat["ecart_route"]:
        raise SystemExit("Fiat hors série mal lue")
    if fiat["temps"] != "3h51" or not fiat["trajet"].endswith("*"):
        raise SystemExit("Fiat temps ou astérisque inattendu")
    a20 = stats_trajet([r for r in lignes if r["bloc"] == "A20 MTL-QC"])
    if (a20["n"], a20["conso"], a20["n_froid"], a20["froid"], a20["n_doux"], a20["doux"], a20["n_ecart"], a20["ecart"]) != (
            25, Decimal("24.5"), 8, Decimal("27.4"), 8, Decimal("20.9"), 9, Decimal("5.2")):
        raise SystemExit("Moyennes A20 inattendues : %s" % (
            a20["n"], a20["conso"], a20["n_froid"], a20["froid"], a20["n_doux"], a20["doux"], a20["n_ecart"], a20["ecart"]))
    tous = [r["ecart_route_d"] for r in lignes if r["ecart_route_d"] is not None and not r["hors_serie"]]
    if len(tous) != 20 or _moyenne(tous) != Decimal("9.7"):
        raise SystemExit("Écart global inattendu : %s %s" % (len(tous), _moyenne(tous)))


def preparer(articles):
    brut = resultats.charger_tableau()
    resultats.attribuer_slugs(brut)
    if any(not str(d.get("trajet", "")).strip() for d in brut):
        raise SystemExit("Trajet vide dans le fichier source")
    lignes = enrichir(brut, charger_nrcan(), articles)
    verifier(lignes)
    return {"lignes": lignes, "origine": "tableau officiel", "brut_n": len(brut),
            "n_masquees": 0}


def csv_texte(lignes, lang):
    buf = io.StringIO()
    writer = csv.writer(buf)
    idx = 1 if lang == "fr" else 2
    writer.writerow([col[idx] for col in COLONNES_CSV])
    for r in lignes:
        writer.writerow([r.get(col[0], "") for col in COLONNES_CSV])
    return buf.getvalue()


def _veh(r):
    return esc(r["constructeur"]) + " " + esc(r["modele"])


def _li_ecart(r, lang):
    temp = _fmt_lang(r["temp_d"], lang) + " °C"
    conso = _fmt_lang(r["conso_d"], lang)
    cote = _fmt_lang(r["cote_route_d"], lang)
    ecart = _signe(r["ecart_route_d"], lang)
    if lang == "fr":
        return "<li>%s, %s : %s kWh/100 km, cote Route %s (%s), écart %s %%</li>" % (
            _veh(r), esc(temp), esc(conso), esc(cote), esc(r["modele_rncan"]), esc(ecart))
    return "<li>%s, %s: %s kWh/100 km, highway rating %s (%s), gap %s%%</li>" % (
        _veh(r), esc(temp), esc(conso), esc(cote), esc(r["modele_rncan"]), esc(ecart))


def _paragraphe_trajet(nom, st, lang):
    if st["n"] == 1:
        r = st["temps_min"]
        if lang == "fr":
            return ("Trajet « %s » : 1 essai, %s, temps normalisé %s, température %s °C, "
                    "consommation %s kWh/100 km.") % (
                esc(nom), esc(_nom(r)), esc(_temps_prose(r["temps"])),
                esc(_fmt_lang(r["temp_d"], lang)), esc(_fmt_lang(r["conso_d"], lang)))
        return ("Route “%s”: 1 run, %s, normalized time %s, temperature %s °C, "
                "consumption %s kWh/100 km.") % (
            esc(nom), esc(_nom(r)), esc(_temps_prose(r["temps"])),
            esc(_fmt_lang(r["temp_d"], lang)), esc(_fmt_lang(r["conso_d"], lang)))
    tmin = _temps_prose(st["temps_min"]["temps"])
    tmax = _temps_prose(st["temps_max"]["temps"])
    temp_min = _fmt_lang(st["temp_min"][0]["temp_d"], lang)
    temp_max = _fmt_lang(st["temp_max"][0]["temp_d"], lang)
    noms_min = _joindre([_nom(r) for r in st["temp_min"]], lang)
    noms_max = _joindre([_nom(r) for r in st["temp_max"]], lang)
    conso = _fmt1(st["conso"]).replace(".", ",") if lang == "fr" else _fmt1(st["conso"])
    if lang == "fr":
        return ("Trajet « %s » : %d essais. Le temps normalisé va de %s (%s) à %s (%s). "
                "La température inscrite va de %s °C (%s) à %s °C (%s). "
                "La consommation moyenne de ces %d essais est de %s kWh/100 km.") % (
            esc(nom), st["n"], esc(tmin), esc(_nom(st["temps_min"])), esc(tmax), esc(_nom(st["temps_max"])),
            esc(temp_min), esc(noms_min), esc(temp_max), esc(noms_max), st["n_conso"], esc(conso))
    return ("Route “%s”: %d runs. Normalized time runs from %s (%s) to %s (%s). "
            "Recorded temperature runs from %s °C (%s) to %s °C (%s). "
            "Mean consumption for these %d runs is %s kWh/100 km.") % (
        esc(nom), st["n"], esc(tmin), esc(_nom(st["temps_min"])), esc(tmax), esc(_nom(st["temps_max"])),
        esc(temp_min), esc(noms_min), esc(temp_max), esc(noms_max), st["n_conso"], esc(conso))


def _paragraphe_froid(st, lang):
    if st["n_froid"] < 2 or st["n_doux"] < 2:
        return ""
    froid = _fmt1(st["froid"]).replace(".", ",") if lang == "fr" else _fmt1(st["froid"])
    doux = _fmt1(st["doux"]).replace(".", ",") if lang == "fr" else _fmt1(st["doux"])
    if lang == "fr":
        return ("À %s °C ou moins (%d essais), la consommation moyenne est de %s kWh/100 km. "
                "À %s °C ou plus (%d essais), elle est de %s kWh/100 km. "
                "Les %d autres essais se situent entre ces deux seuils et n'entrent dans aucun des deux groupes. "
                "Les seuils servent à lire le tableau. Ils ne sont pas des catégories du fichier.") % (
            _fmt_lang(SEUIL_FROID, lang), st["n_froid"], esc(froid),
            _fmt_lang(SEUIL_DOUX, lang), st["n_doux"], esc(doux), st["n_milieu"])
    return ("At %s °C or below (%d runs), mean consumption is %s kWh/100 km. "
            "At %s °C or above (%d runs), it is %s kWh/100 km. "
            "The other %d runs fall between the two thresholds and are in neither group. "
            "The thresholds are a way to read the table. They are not categories in the file.") % (
        _fmt_lang(SEUIL_FROID, lang), st["n_froid"], esc(froid),
        _fmt_lang(SEUIL_DOUX, lang), st["n_doux"], esc(doux), st["n_milieu"])


def _groupes(lignes):
    """A20 MTL-QC d'abord, astérisque compris. La Fiat hors série n'y entre pas."""
    utiles = [r for r in lignes if not r["hors_serie"]]
    groupes = []
    a20 = [r for r in utiles if r["bloc"] == "A20 MTL-QC"]
    if a20:
        groupes.append(("A20 MTL-QC", a20))
    vus = []
    for r in utiles:
        if r["bloc"] == "A20 MTL-QC" or r["trajet"] in vus:
            continue
        vus.append(r["trajet"])
    for nom in vus:
        groupes.append((nom, [r for r in utiles if r["trajet"] == nom]))
    return groupes


def constats(lignes, lang):
    blocs = []
    for nom, groupe in _groupes(lignes):
        st = stats_trajet(groupe)
        parties = ["<p>%s</p>" % _paragraphe_trajet(nom, st, lang)]
        if any(r["trajet"].endswith("*") for r in groupe):
            if lang == "fr":
                parties.append("<p>Certaines lignes sont écrites « A20 MTL-QC* » dans le tableau source. L'astérisque est marqué * dans le tableau source. Il est conservé tel quel, sans interprétation.</p>")
            else:
                parties.append("<p>Some rows are written “A20 MTL-QC*” in the source table. The asterisk is marked * in the source table. It is kept as written, with no further reading.</p>")
        froid = _paragraphe_froid(st, lang)
        if froid:
            parties.append("<p>%s</p>" % froid)
        if st["ecarts"]:
            items = "\n".join(_li_ecart(r, lang) for r in st["ecarts"])
            moyenne = ""
            if st["n_ecart"] >= 2:
                if lang == "fr":
                    moyenne = ("<p>Moyenne de ces %d écarts, pour le trajet « %s » seulement : %s %%. "
                               "Les températures de ces essais ne sont pas les mêmes. Ce n'est pas le même véhicule mesuré deux fois.</p>") % (
                        st["n_ecart"], esc(nom), esc(_signe(st["ecart"], lang)))
                else:
                    moyenne = ("<p>Mean of these %d gaps, for the route “%s” only: %s%%. "
                               "These runs were not at the same temperature. This is not the same vehicle measured twice.</p>") % (
                        st["n_ecart"], esc(nom), esc(_signe(st["ecart"], lang)))
            parties.append("<ul>\n%s\n</ul>\n%s" % (items, moyenne))
        blocs.append("<h3>%s</h3>\n%s" % (esc(nom), "\n".join(parties)))
    tous = [r["ecart_route_d"] for r in lignes if r["ecart_route_d"] is not None and not r["hors_serie"]]
    moy = _moyenne(tous)
    if lang == "fr":
        melange = ("<h3>Tous les trajets confondus</h3>\n<p>%d essais ont une cote Route appariée. "
                   "La moyenne de ces écarts est de %s %%. Cette moyenne mélange les trajets et les températures. "
                   "Elle ne remplace pas les moyennes par trajet. La Fiat hors série n'y est pas.</p>") % (len(tous), esc(_signe(moy, lang)))
        affichee = ("<h3>Consommation affichée</h3>\n<p>Le fichier n'inscrit la consommation du tableau de bord pour aucun essai. "
                    "L'écart avec cette valeur n'est pas calculé.</p>")
        leaf = next(r for r in lignes if r["autonomie_pdm"])
        pdm = ("<h3>Autonomie PdM</h3>\n<p>L'autonomie PdM est calculée seulement quand une source cite la capacité utile. "
               "Nissan indique 75 kWh sous l'intitulé « Usage/Net Battery Capacity » pour la LEAF SV+ 2026 "
               "(<a href=\"%s\">fiche du constructeur</a>). "
               "À %s kWh/100 km, l'autonomie PdM est de %s km. L'essai s'est fait à %s °C. "
               "Le guide de RNCan estime %s km pour ce modèle, sur une charge complète. "
               "Pour les autres essais, le fichier donne une capacité en kWh sans dire si elle est utile ou brute. "
               "L'autonomie PdM reste vide.</p>") % (
            esc(leaf["url_utile"]), esc(_fmt_lang(leaf["conso_d"], lang)), esc(_fmt_lang(leaf["autonomie_pdm_d"], lang)),
            esc(_fmt_lang(leaf["temp_d"], lang)), esc(_fmt_lang(Decimal(leaf["autonomie_rncan"]), lang)))
    else:
        melange = ("<h3>All routes combined</h3>\n<p>%d runs have a matched highway rating. "
                   "The mean of these gaps is %s%%. This mean mixes routes and temperatures. "
                   "It does not replace the per-route means. The Fiat, outside the series, is not included.</p>") % (len(tous), esc(_signe(moy, lang)))
        affichee = ("<h3>Displayed consumption</h3>\n<p>The file does not record the onboard displayed consumption for any run. "
                    "The gap against that value is not calculated.</p>")
        leaf = next(r for r in lignes if r["autonomie_pdm"])
        fiat = next(r for r in lignes if r["hors_serie"])
        fiat_html = ("<h3>Outside the series</h3>\n<p>The 2025 Fiat 500e is shown apart: normalized time %s, temperature %s °C, "
                     "consumption %s kWh/100 km. That consumption is approximate. It is left out of every average, "
                     "and no gap is calculated from it. Its route is written %s.</p>") % (
            esc(_temps_prose(fiat["temps"])), esc(_fmt_lang(fiat["temp_d"], lang)), esc(fiat["conso"]), esc(fiat["trajet"]))
        pdm = ("<h3>PdM range</h3>\n<p>PdM range is calculated only when a source cites usable capacity. "
               "Nissan lists 75 kWh as “Usage/Net Battery Capacity” for the 2026 LEAF SV+ "
               "(<a href=\"%s\">manufacturer specifications</a>). "
               "At %s kWh/100 km, PdM range is %s km. The run was at %s °C. "
               "The NRCan guide estimates %s km for this model, on a full charge. "
               "For the other runs, the file gives a kWh capacity without saying whether it is usable or gross. "
               "PdM range is left blank.</p>") % (
            esc(leaf["url_utile"]), esc(_fmt_lang(leaf["conso_d"], lang)), esc(_fmt_lang(leaf["autonomie_pdm_d"], lang)),
            esc(_fmt_lang(leaf["temp_d"], lang)), esc(_fmt_lang(Decimal(leaf["autonomie_rncan"]), lang)))
    if lang == "fr":
        fiat = next(r for r in lignes if r["hors_serie"])
        fiat_html = ("<h3>Hors série</h3>\n<p>La Fiat 500e 2025 est affichée à part : temps normalisé %s, température %s °C, "
                     "consommation %s kWh/100 km. Cette consommation est approximative. Elle n'entre dans aucune moyenne, "
                     "et aucun écart n'est calculé à partir d'elle. Son trajet est écrit %s.</p>") % (
            esc(_temps_prose(fiat["temps"])), esc(_fmt_lang(fiat["temp_d"], lang)), esc(fiat["conso"]), esc(fiat["trajet"]))
    return "\n".join(blocs) + "\n" + melange + "\n" + affichee + "\n" + fiat_html + "\n" + pdm


def _compte_trajets(lignes):
    ordre, comptes = [], {}
    for r in lignes:
        if r["trajet"] not in comptes:
            ordre.append(r["trajet"])
            comptes[r["trajet"]] = 0
        comptes[r["trajet"]] += 1
    return [(nom, comptes[nom]) for nom in ordre]


def methode(lignes, lang):
    items = []
    for nom, n in _compte_trajets(lignes):
        items.append("<li>%s : %d</li>" % (esc(nom), n) if lang == "fr" else "<li>%s: %d</li>" % (esc(nom), n))
    liste = "<ul>\n%s\n</ul>" % "\n".join(items)
    if lang == "fr":
        return """<div class="boite">
<p>Le temps normalisé additionne la conduite et les recharges. Les pauses sont retranchées. Le chronomètre s'arrête au jalon de 500 km.</p>
<p>Le libellé <strong>A20 MTL-QC</strong> est l'aller-retour LaSalle–Lévis par l'autoroute 20 : départ tôt le matin, 110 km/h, bornes du Québec. C'est le format décrit sur la <a href="/methodologie/">page méthodologie</a>. Quand le tableau source écrit « A20 MTL-QC* », l'astérisque est conservé tel quel. Il est marqué * dans le tableau source, sans autre interprétation.</p>
<p>Les autres libellés sont recopiés tels qu'ils sont écrits. Le tableau ne donne pas, pour eux, de vitesse cible ni de point de départ. On ne les complète pas.</p>
<p>La Fiat 500e 2025 est hors série. Sa consommation est notée approximative. Elle n'entre dans aucune moyenne, et aucun écart n'est calculé à partir d'elle.</p>
%s
<p>Écart (%%) = (consommation mesurée moins cote Route) divisé par la cote Route, fois 100. Un écart positif veut dire que l'essai a consommé plus que la cote Route.</p>
<p>Autonomie PdM (km) = capacité utile (kWh) divisée par la consommation mesurée (kWh/100 km), fois 100. On ne la calcule que si une source dit la capacité utile ou nette. Ce n'est pas une cote officielle.</p>
<p>La cote Route de RNCan mélange l'autoroute et la route rurale. L'autonomie du guide est une distance estimée sur une charge complète. Les deux ne décrivent pas le même essai. Chaque essai est un seul trajet, dans les conditions du jour. La colonne Saison désigne les pneus, pas la température.</p>
</div>""" % liste
    return """<div class="boite">
<p>Normalized time adds driving and charging. Breaks are subtracted. The clock stops at the 500 km mark.</p>
<p>The label <strong>A20 MTL-QC</strong> is the LaSalle–Lévis round trip on Highway 20: an early-morning start, 110 km/h, and Quebec's chargers. That format is described on the <a href="/en/methodology/">methodology page</a>. Where the source table writes “A20 MTL-QC*”, the asterisk is kept as written. It is marked * in the source table, with no further reading.</p>
<p>The other labels are copied as written. For those labels, the table does not give a target speed or a starting point. We do not fill them in.</p>
<p>The 2025 Fiat 500e is outside the series. Its consumption is marked approximate. It is left out of every average, and no gap is calculated from it.</p>
%s
<p>Gap (%%) = (measured consumption minus the highway rating) divided by the highway rating, times 100. A positive gap means the run used more energy than the highway rating.</p>
<p>PdM range (km) = usable capacity (kWh) divided by measured consumption (kWh/100 km), times 100. We calculate it only when a source calls the capacity usable or net. It is not an official rating.</p>
<p>NRCan's highway rating mixes open highway and rural driving. The guide's range is an estimated distance on a full charge. The two do not describe the same test. Each run is a single trip, in that day's conditions. The Season column is the tires, not the temperature.</p>
</div>""" % liste


def _cellule(texte, numerique=False):
    classe = ' class="num"' if numerique else ""
    return "<td%s>%s</td>" % (classe, esc(texte) if texte != "" else "")


def tableau(lignes, lang):
    if lang == "fr":
        titres = ["Véhicule", "Année", "Date", "Trajet", "Pneus", "Temp. (°C)", "Temps",
                  "Conso", "Conso affichée", "Écart affichée (%)", "Cote Route", "Écart Route (%)",
                  "Autonomie RNCan (km)", "Autonomie PdM (km)", "Recharges", "Pmax (kW)", "Lien"]
        legende = "Essais du Défi 500 km. Une cellule vide n'est pas au fichier. S/O est écrit tel quel."
    else:
        titres = ["Vehicle", "Year", "Date", "Route", "Tires", "Temp. (°C)", "Time",
                  "Consumption", "Displayed", "Displayed gap (%)", "Highway rating", "Highway gap (%)",
                  "NRCan range (km)", "PdM range (km)", "Charging stops", "Peak kW", "Link"]
        legende = "500 km Challenge runs. An empty cell is not in the file. N/A is kept as written when the file says S/O."
    entete = "".join("<th scope=\"col\">%s</th>" % esc(t) for t in titres)
    corps = []
    for r in lignes:
        liens = []
        if r["lien_fiche"]:
            href = "/en/results/%s/" % r["slug"] if lang == "en" else r["lien_fiche"]
            lib = "Fiche" if lang == "fr" else "Run page"
            liens.append('<a href="%s">%s</a>' % (esc(href), lib))
        if r["lien_article"]:
            href = r["lien_article"].replace("/blog/", "/en/blog/") if lang == "en" else r["lien_article"]
            lib = "Article" if lang == "fr" else "Article"
            liens.append('<a href="%s">%s</a>' % (esc(href), lib))
        if r["lien_video"]:
            lib = "Vidéo" if lang == "fr" else "Video"
            liens.append('<a href="%s">%s</a>' % (esc(r["lien_video"]), lib))
        temp = _fmt_lang(r["temp_d"], lang) if r["temp_d"] is not None else ""
        if r["temp_min"]:
            mini = _fmt_lang(Decimal(r["temp_min"]), lang)
            temp = "%s (min. %s)" % (temp, mini) if lang == "fr" else "%s (min. %s)" % (temp, mini)
        cote = _fmt_lang(Decimal(r["cote_route"]), lang) if r["cote_route"] else ""
        if r["modele_rncan"]:
            cote = "%s <small>%s</small>" % (cote, esc(r["modele_rncan"])) if cote else ""
        auton = _fmt_lang(Decimal(r["autonomie_rncan"]), lang) if r["autonomie_rncan"] else ""
        if r["autonomies_distinctes"] and not r["autonomie_rncan"]:
            vals = ", ".join(_fmt_lang(Decimal(v), lang) for v in r["autonomies_distinctes"])
            auton = ("<small>%s km au guide, selon la ligne</small>" % esc(vals)) if lang == "fr" else (
                "<small>%s km in the guide, depending on the row</small>" % esc(vals))
        pdm = _fmt_lang(r["autonomie_pdm_d"], lang) if r["autonomie_pdm_d"] is not None else ""
        cellules = [
            "<th scope=\"row\">%s</th>" % _veh(r),
            _cellule(r["annee"]),
            _cellule(r["date"]),
            _cellule(r["trajet"]),
            _cellule(r["saison"]),
            _cellule(temp, True),
            _cellule(r["temps"], True),
            _cellule(_fmt_lang(r["conso_d"], lang) if r["conso_d"] is not None else r["conso"], True),
            _cellule(""),
            _cellule(""),
            "<td class=\"num\">%s</td>" % cote,
            _cellule(_signe(r["ecart_route_d"], lang) if r["ecart_route_d"] is not None else "", True),
            "<td class=\"num\">%s</td>" % auton,
            _cellule(pdm, True),
            _cellule(r["recharges"], True),
            _cellule("S/O" if r["pmax"] == "S/O" and lang == "fr" else ("N/A" if r["pmax"] == "S/O" else r["pmax"]), True),
            "<td>%s</td>" % (" · ".join(liens)),
        ]
        corps.append("<tr>%s</tr>" % "".join(cellules))
    return """<div class="scroll" tabindex="0">
<table class="essais">
<caption>%s</caption>
<thead><tr>%s</tr></thead>
<tbody>
%s
</tbody>
</table>
</div>""" % (esc(legende), entete, "\n".join(corps))


CSS = """
<style>
.article.donnees .boite{border:1px solid var(--line);background:var(--bg-2);border-radius:18px;padding:18px 22px;margin:18px 0 8px}
.article.donnees .boite p:last-child{margin-bottom:0}
.article.donnees .scroll{overflow-x:auto;border:1px solid var(--line);border-radius:16px;margin:16px 0}
.article.donnees table.essais{display:table;width:max-content;min-width:100%;border-collapse:collapse;margin:0}
.article.donnees table.essais th,.article.donnees table.essais td{white-space:nowrap;padding:8px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
.article.donnees table.essais td.num{text-align:right;font-family:var(--mono);font-size:14px}
.article.donnees table.essais small{display:block;max-width:16em;white-space:normal;color:var(--muted);font-size:12px;font-family:var(--body)}
.article.donnees h3{font-size:22px;margin-top:1.4em}
</style>
"""

JS = """
<script>
(function(){
  var table = document.querySelector(".donnees table.essais");
  if (!table) return;
  var ths = table.querySelectorAll("thead th");
  ths.forEach(function(th, i){
    th.tabIndex = 0;
    th.style.cursor = "pointer";
    function trier(){
      var desc = th.getAttribute("aria-sort") === "ascending";
      ths.forEach(function(x){ x.removeAttribute("aria-sort"); });
      th.setAttribute("aria-sort", desc ? "descending" : "ascending");
      var rows = Array.prototype.slice.call(table.tBodies[0].rows);
      rows.sort(function(a, b){
        var ta = a.cells[i].textContent.trim(), tb = b.cells[i].textContent.trim();
        var na = parseFloat(ta.replace(",", ".").replace("+", ""));
        var nb = parseFloat(tb.replace(",", ".").replace("+", ""));
        var videA = ta === "", videB = tb === "";
        if (videA || videB) return videA - videB;
        var c = (!isNaN(na) && !isNaN(nb)) ? na - nb : ta.localeCompare(tb, "fr");
        return desc ? -c : c;
      });
      rows.forEach(function(r){ table.tBodies[0].appendChild(r); });
    }
    th.addEventListener("click", trier);
    th.addEventListener("keydown", function(e){ if (e.key === "Enter" || e.key === " ") { e.preventDefault(); trier(); } });
  });
})();
</script>
"""


def contenu(lignes, lang):
    n = len(lignes)
    csv_href = "/en/data/500-km-challenge.csv" if lang == "en" else "/donnees/defi-500-km.csv"
    accueil = "/en/" if lang == "en" else "/"
    nom_accueil = "Home" if lang == "en" else "Accueil"
    if lang == "fr":
        titre = "Autonomie réelle des véhicules électriques : les mesures du Défi 500 km"
        ouverture = ("Cette page reprend les %d lignes du tableau officiel du Défi 500 km : "
                     "17 essais sur d'autres trajets, 25 essais sur la boucle A20 MTL-QC, "
                     "et la Fiat 500e 2025 hors série. "
                     "Les dates d'essai n'y sont pas. On ne les ajoute pas. "
                     "Une cellule vide veut dire que la valeur n'est pas au tableau.") % n
        h_methode = "Méthode"
        h_constats = "Ce que les essais montrent"
        h_tableau = "Tous les essais"
        intro_tableau = ("Les lignes suivent l'ordre du tableau officiel. On peut trier une colonne en cliquant son titre. "
                         "Sans script, toutes les lignes restent là. S/O est la marque du tableau quand la recharge ne s'applique pas.")
        h_courbes = "Courbes de recharge"
        courbes = ("Le fichier ne contient pas de courbe de recharge, c'est-à-dire une suite de puissances selon le niveau de charge. "
                   "Cette page n'en publie pas.")
        h_sources = "Sources"
        source_fichier = "Tableau officiel, fichier CSV"
        source_nrcan = ("Cotes de <a href=\"%s\">Ressources naturelles Canada</a>, %s, colonne « Route (kWh/100 km) » et colonne « Autonomie (km) ». "
                        "Le guide appelle l'autonomie la distance estimée sur une batterie pleine. "
                        "Les cotes du guide sont reprises sous la Licence du gouvernement ouvert.") % (esc(NRCAN_URL), esc(NRCAN_TITRE))
        telechargement = "Télécharger le CSV"
        lib_resultats = "Tableau des résultats"
        resultats_href = "/resultats/"
    else:
        titre = "Real-world electric vehicle range: 500 km Challenge measurements"
        ouverture = ("This page repeats the %d rows of the official 500 km Challenge table: "
                     "17 runs on other routes, 25 runs on the A20 MTL-QC loop, "
                     "and the 2025 Fiat 500e outside the series. "
                     "Test dates are not in the table. We do not add them. "
                     "An empty cell means the value is not in the table.") % n
        h_methode = "Method"
        h_constats = "What the runs show"
        h_tableau = "Every run"
        intro_tableau = ("The rows follow the order of the official table. Click a heading to sort. "
                         "Without the script, every row is still there. S/O in the table is shown as N/A when charging does not apply.")
        h_courbes = "Charging curves"
        courbes = ("The file does not contain charging curves, meaning a series of power readings against state of charge. "
                   "This page does not publish any.")
        h_sources = "Sources"
        source_fichier = "Official table, CSV file"
        source_nrcan = ("<a href=\"%s\">Natural Resources Canada</a> ratings, %s, “Route (kWh/100 km)” column and “Autonomie (km)” column. "
                        "The guide's range is the estimated distance on a full battery. "
                        "The guide's ratings are reused under the Open Government Licence.") % (esc(NRCAN_URL), esc(NRCAN_TITRE))
        telechargement = "Download the CSV"
        lib_resultats = "Results table"
        resultats_href = "/en/results/"
    return CSS + """<main>
  <article class="wrap article donnees">
    <p><a href="%s">%s</a></p>
    <span class="eyebrow">%s</span>
    <h1>%s</h1>
    <p>%s</p>
    <h2>%s</h2>
    %s
    <h2>%s</h2>
    %s
    <h2>%s</h2>
    <p>%s</p>
    <p><a class="btn btn-line" href="%s">%s</a></p>
    %s
    <h2>%s</h2>
    <p>%s</p>
    <h2>%s</h2>
    <ul>
      <li><a href="%s">%s</a></li>
      <li>%s</li>
      <li><a href="%s">%s</a></li>
    </ul>
  </article>
</main>
%s""" % (
        esc(accueil), esc(nom_accueil),
        "500 km Challenge" if lang == "en" else "Défi 500 km",
        esc(titre), ouverture,
        esc(h_methode), methode(lignes, lang),
        esc(h_constats), constats(lignes, lang),
        esc(h_tableau), intro_tableau,
        esc(csv_href), esc(telechargement),
        tableau(lignes, lang),
        esc(h_courbes), courbes,
        esc(h_sources),
        esc(csv_href), esc(source_fichier),
        source_nrcan,
        esc(resultats_href), esc(lib_resultats),
        JS,
    )


def description(lang):
    if lang == "fr":
        return ("43 essais du Défi 500 km : trajet, température, temps, consommation et écart avec la cote Route de RNCan quand le modèle correspond.")
    return ("43 runs from the 500 km Challenge: route, temperature, time, consumption and the gap versus the NRCan highway rating when the model matches.")


def titre(lang):
    if lang == "fr":
        return "Autonomie réelle des véhicules électriques : les mesures du Défi 500 km"
    return "Real-world electric vehicle range: 500 km Challenge measurements"


def noeud_dataset(lang, url, csv_url, id_org):
    if lang == "fr":
        variables = [
            ("Consommation moyenne", "kWh/100 km", "Consommation mesurée sur l'essai."),
            ("Consommation affichée", "kWh/100 km", "Consommation affichée au tableau de bord, si le fichier l'inscrit."),
            ("Cote Route RNCan", "kWh/100 km", "Colonne Route du guide de RNCan, véhicules électriques à batterie 2012-2026."),
            ("Écart avec la cote Route", "%", "(consommation mesurée moins cote Route) divisé par la cote Route, fois 100."),
            ("Écart avec la consommation affichée", "%", "Non calculé : la consommation affichée n'est pas au fichier."),
            ("Température", "°C", "Température inscrite pour l'essai."),
            ("Temps normalisé", "h", "Conduite et recharges, pauses retranchées."),
            ("Autonomie PdM", "km", "Capacité utile divisée par la consommation mesurée, fois 100."),
            ("Autonomie RNCan", "km", "Distance estimée du guide sur une charge complète."),
            ("Puissance maximale de recharge", "kW", "Puissance maximale inscrite, si la cellule est remplie."),
            ("Trajet", "libellé", "Libellé de trajet inscrit au fichier."),
        ]
        technique = ("Aller-retour routier. Pour le libellé A20 QC MTL : LaSalle–Lévis, autoroute 20, 110 km/h, "
                     "chronomètre arrêté à 500 km, pauses retranchées. Les autres libellés sont ceux du fichier.")
        nom = titre("fr")
    else:
        variables = [
            ("Average consumption", "kWh/100 km", "Consumption measured on the run."),
            ("Displayed consumption", "kWh/100 km", "Onboard displayed consumption, if the file records it."),
            ("NRCan highway rating", "kWh/100 km", "Route column of the NRCan battery-electric ratings, 2012-2026."),
            ("Gap versus highway rating", "%", "(measured consumption minus highway rating) divided by the highway rating, times 100."),
            ("Gap versus displayed consumption", "%", "Not calculated: displayed consumption is not in the file."),
            ("Temperature", "°C", "Temperature recorded for the run."),
            ("Normalized time", "h", "Driving and charging, with breaks subtracted."),
            ("PdM range", "km", "Usable capacity divided by measured consumption, times 100."),
            ("NRCan range", "km", "The guide's estimated distance on a full charge."),
            ("Peak charging power", "kW", "Peak power recorded, when the cell is filled in."),
            ("Route", "", "Route label recorded in the file."),
        ]
        technique = ("A road round trip. For the label A20 QC MTL: LaSalle–Lévis, Highway 20, 110 km/h, "
                     "clock stopped at 500 km, breaks subtracted. Other labels are those in the file.")
        nom = titre("en")
    return {
        "@type": "Dataset",
        "@id": url + "#dataset",
        "name": nom,
        "description": description(lang) + (" Les dates des essais ne sont pas inscrites au fichier." if lang == "fr"
                                            else " Test dates are not recorded in the file."),
        "url": url,
        "inLanguage": "fr-CA" if lang == "fr" else "en-CA",
        "creator": {"@id": id_org},
        "publisher": {"@id": id_org},
        "datePublished": DATE_PAGE,
        "dateModified": DATE_PAGE,
        "measurementTechnique": technique,
        "variableMeasured": [
            {cle: val for cle, val in (
                ("@type", "PropertyValue"), ("name", nom_v), ("unitText", unite), ("description", desc)
            ) if cle != "unitText" or unite}
            for nom_v, unite, desc in variables
        ],
        "distribution": [{
            "@type": "DataDownload",
            "encodingFormat": "text/csv",
            "contentUrl": csv_url,
        }],
        "isBasedOn": [
            {"@type": "Dataset", "name": "Tableau officiel du Défi 500 km" if lang == "fr" else "Official 500 km Challenge table"},
            {"@type": "Dataset", "name": NRCAN_TITRE, "url": NRCAN_URL,
             "creator": {"@type": "Organization", "name": "Ressources naturelles Canada" if lang == "fr" else "Natural Resources Canada"},
             "dateModified": NRCAN_DATE},
        ],
    }


def resume_chiffres(lignes):
    """Chiffres pour le rapport, calculés sur les mêmes lignes que la page."""
    a20 = stats_trajet([r for r in lignes if r["bloc"] == "A20 MTL-QC" and not r["hors_serie"]])
    tous = [r["ecart_route_d"] for r in lignes if r["ecart_route_d"] is not None and not r["hors_serie"]]
    temps = [r["temp_d"] for r in lignes if r["temp_d"] is not None and not r["hors_serie"]]
    return {
        "n": len(lignes),
        "n_hors": sum(1 for r in lignes if r["hors_serie"]),
        "trajets": _compte_trajets(lignes),
        "temp_min": min(temps),
        "temp_max": max(temps),
        "a20_conso": a20["conso"],
        "a20_froid": a20["froid"],
        "a20_n_froid": a20["n_froid"],
        "a20_doux": a20["doux"],
        "a20_n_doux": a20["n_doux"],
        "a20_ecart": a20["ecart"],
        "a20_n_ecart": a20["n_ecart"],
        "ecart_tous": _moyenne(tous),
        "n_ecart": len(tous),
        "n_affichee": sum(1 for r in lignes if r["conso_affichee"]),
        "n_pdm": sum(1 for r in lignes if r["autonomie_pdm"]),
    }
