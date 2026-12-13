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

Autonomie validée PDM : capacité de batterie utilisable du tableau officiel
divisée par la consommation mesurée, fois 100, moins 2 % de marge. Pas de
calcul pour la ligne hors série (consommation approximative).
"""
import csv
import io
import json
import re
import unicodedata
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
NRCAN_2027_CSV = ROOT / "data" / "nrcan-2027-extrait.csv"
NRCAN_URL = "https://ouvert.canada.ca/data/fr/dataset/98f1a129-f628-4ce4-b24d-6f16bf24dd64"
NRCAN_TITRE = "Véhicules électriques à batterie 2012-2026 (2026-09-29)"
NRCAN_DATE = "2026-09-29"
# Nissan nomme cette valeur « Usage/Net Battery Capacity » pour les trois versions
# S+, SV+ et Platinum+ de la LEAF 2026. Le fichier d'essai inscrit aussi 75.
NISSAN_LEAF_URL = "https://www.nissanusa.com/vehicles/electric-cars/leaf/specs-trims.html"
SEUIL_FROID = Decimal("0")
SEUIL_DOUX = Decimal("15")
UN = Decimal("0.1")
MARGE = Decimal("0.98")  # marge de 2 % sur l'autonomie validée PDM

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
    ("Kia", "EV6 Land AWD 2025"): [
        ("2025", "Kia", 'EV6 Land AWD (19" Wheels)'),
    ],
    ("BMW", "i4 eDrive40 2025"): [
        ("2025", "BMW", 'i4 eDrive40 Gran Coupe (18" Wheels)'),
    ],
    ("BMW", "iX3 50 Drive 21po 2027"): [
        ("2027", "BMW", 'iX3 50 xDrive (21" Summer Tires)'),
    ],
    ("Kia", "EV5 GT-Line 2RM 2027"): [
        ("2027", "Kia", "EV5 GT-Line"),
    ],
    ("Chevrolet", "Bolt RS 2027"): [
        ("2027", "Chevrolet", "Bolt"),
    ],
    ("Tesla", "Model 3 LR 2023"): [
        ("2023", "Tesla", "Model 3 Long Range AWD"),
    ],
    ("Chevrolet", "Equinox EV 2RS FWD"): [
        ("2025", "Chevrolet", "Equinox EV"),
    ],
    ("Tesla", "Model 3 RWD 2024"): [
        ("2024", "Tesla", "Model 3 RWD"),
    ],
    ("VW", "ID4 Pro S AWD 2023"): [
        ("2023", "Volkswagen", "ID.4 AWD Pro"),
    ],
    ("Mercedes-Benz", "EQE500 SUV"): [
        ("2023", "Mercedes-Benz", "EQE 500 4MATIC SUV"),
    ],
    ("Nissan", "Ariya P+ e-4force 2023"): [
        ("2024", "Nissan", "ARIYA Evolve+ e-4ORCE"),
    ],
    ("Rivian", "R1T Dual Max Pack 2025"): [
        ("2025", "Rivian", 'R1T Dual Max (20" Wheels)'),
    ],
    ("Hyundai", "IONIQ5 AWD 2025"): [
        ("2025", "Hyundai", 'IONIQ 5 Long Range AWD (19" Wheels)'),
    ],
    ("Porsche", "Macan Électrique RWD 2025"): [
        ("2025", "Porsche", "Macan Electric"),
    ],
    ("Polestar", "3 Dual Motor 2025"): [
        ("2025", "Polestar", '3 Long Range Dual Motor (20" Wheels)'),
    ],
    ("Hyundai", "IONIQ9 AWD 21po 2026"): [
        ("2026", "Hyundai", "IONIQ 9 AWD"),
    ],
    ("Cadillac", "Lyriq AWD 2025"): [
        ("2025", "Cadillac", "LYRIQ AWD (11.5 kW Charger)"),
    ],
    ("Mini", "Countryman SE 2025"): [
        ("2025", "MINI", 'Countryman SE ALL4 (18" Wheels)'),
    ],
    ("Volvo", "EX30 RWD 2025"): [
        ("2025", "Volvo", 'EX30 Single Motor Extended Range (18" Wheels)'),
    ],
    ("Chevrolet", "Blazer EV RS 2024"): [
        ("2024", "Chevrolet", "Blazer EV RS"),
    ],
    ("Toyota", "bZ XLE AWD 2026"): [
        ("2026", "Toyota", "bZ AWD"),
    ],
    ("Hyundai", "Kona EV 2025"): [
        ("2025", "Hyundai", 'Kona Electric (17" Wheels)'),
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
    ("capacite_utile", "Capacité utilisable (kWh)", "Usable capacity (kWh)"),
    ("source_utile", "Source de la capacité utilisable", "Usable capacity source"),
    ("autonomie_pdm", "Autonomie validée PDM (km)", "PDM validated range (km)"),
    ("autonomie_conservee", "Autonomie conservée (%)", "Range retained (%)"),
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
    index = {}
    for chemin in (NRCAN_CSV, NRCAN_2027_CSV):
        texte = chemin.read_text(encoding="utf-8-sig")
        for row in csv.DictReader(io.StringIO(texte)):
            cle = (row["Année modèle"].strip(), row["Marque"].strip(), row["Modèle"].strip())
            index[cle] = {
                "route": _num(row["Route (kWh/100 km)"]),
                "autonomie": _num(row["Autonomie (km)"]),
                "nom": row["Modèle"].strip(),
            }
    return index


# Autonomie retenue quand le guide donne plusieurs valeurs pour un même essai.
AUTONOMIE_RETENUE = {
    ("Cadillac", "Vistiq Sport 2026"): 491,  # chargeur de 11,5 kW (483 km avec celui de 19,2 kW)
}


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
    if cle in AUTONOMIE_RETENUE:
        autonomie = Decimal(AUTONOMIE_RETENUE[cle])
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
        capacite = _num(d["batterie"])
        # Pas d'écart à partir d'une consommation approximative, même si le guide a une ligne.
        if d.get("hors_serie"):
            assoc_calcul = None
        else:
            assoc_calcul = assoc
        ecart_route = _q((conso - assoc_calcul["route"]) / assoc_calcul["route"] * 100) if assoc_calcul and conso is not None else None
        autonomie_pdm = None
        if capacite is not None and conso is not None and conso != 0 and not d.get("hors_serie"):
            autonomie_pdm = (capacite / conso * 100 * MARGE).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        autonomie_rncan = assoc["autonomie"] if assoc and not d.get("hors_serie") else None
        conservee = (autonomie_pdm / autonomie_rncan * 100) if autonomie_pdm is not None and autonomie_rncan else None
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
            "autonomie_rncan_d": autonomie_rncan,
            "autonomies_distinctes": [_fmt(v) for v in assoc["autonomies_distinctes"]] if assoc and not d.get("hors_serie") else [],
            "capacite_fichier": _fmt(_num(d["batterie"])) if _num(d["batterie"]) is not None else "",
            "capacite_utile": _fmt(capacite) if capacite is not None and not d.get("hors_serie") else "",
            "source_utile": (utile["source"] if utile else "Tableau officiel du Défi 500 km, capacité de batterie") if capacite is not None and not d.get("hors_serie") else "",
            "url_utile": utile["url"] if utile and not d.get("hors_serie") else "",
            "autonomie_pdm": _fmt(autonomie_pdm) if autonomie_pdm is not None else "",
            "autonomie_pdm_d": autonomie_pdm,
            "autonomie_conservee": _fmt(conservee.quantize(Decimal("1"), rounding=ROUND_HALF_UP)) if conservee is not None else "",
            "autonomie_conservee_d": conservee,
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
        ("Nissan", "LEAF SV+ 2026"): ("11.1", "", "463", "-15", "22.1"),
        ("Ford", "F150 Lightning Plat. 2024"): ("17.7", "", "483", "0", "41.2"),
        ("Kia", "EV9 Land AWD 2025"): ("20.4", "", "451", "-17", "33.7"),
        ("Cadillac", "Optiq Sport 2025"): ("9.4", "", "486", "8", "24.4"),
        ("Cadillac", "Vistiq Sport 2026"): ("9.3", "", "491", "2", "29.4"),
        ("Chevrolet", "Silverado EV 4WT 2024"): ("-3.4", "", "724", "8", "34.5"),
        ("Kia", "EV4 GT-Line 2026"): ("-15.1", "", "488", "10", "17.4"),
        ("Polestar", "4 Dual Motor LR 2026"): ("-4.6", "", "451", "3", "24.9"),
        ("Ford", "Mach-e LR AWD 2024"): ("7.6", "", "483", "9", "24"),
        ("Hyundai", "Ioniq5 RWD 2024"): ("19.8", "", "488", "3", "26"),
        ("Kia", "EV5 GT-Line 2RM 2027"): ("-5.5", "", "457", "15", "20.8"),
        ("Kia", "EV6 Land AWD 2025"): ("-8.2", "", "475", "15", "20.2"),
        ("BMW", "i4 eDrive40 2025"): ("32.3", "", "512", "-20", "25"),
        ("Chevrolet", "Bolt RS 2027"): ("3.0", "", "422", "6", "20.4"),
        ("BMW", "iX3 50 Drive 21po 2027"): ("0.5", "", "641", "-6", "21.4"),
        ("Porsche", "Macan Électrique RWD 2025"): ("-20.3", "", "507", "22", "18.5"),
        ("Toyota", "bZ XLE AWD 2026"): ("37.7", "", "468", "-12", "26.3"),
        ("Chevrolet", "Equinox EV 2RS FWD"): ("9.9", "", "513", "24", "23.3"),
    }
    for cle, (ecart, pdm, auton, temp, conso) in attendus.items():
        r = par[cle]
        obtenu = (r["ecart_route"], r["autonomie_rncan"], r["temp"], r["conso"])
        if obtenu != (ecart, auton, temp, conso):
            raise SystemExit("Contrôle %s : %s" % (cle, obtenu))
    for cle, attendu in ((("Nissan", "LEAF SV+ 2026"), "333"), (("Tesla", "Model Y LR 2020"), "327"),
                         (("Chevrolet", "Silverado EV 4WT 2024"), "608")):
        if par[cle]["autonomie_pdm"] != attendu:
            raise SystemExit("Autonomie validée PDM %s : %s au lieu de %s" % (cle, par[cle]["autonomie_pdm"], attendu))
    if par[("Nissan", "LEAF SV+ 2026")]["autonomie_conservee"] != "72":
        raise SystemExit("Autonomie conservée LEAF : %s" % par[("Nissan", "LEAF SV+ 2026")]["autonomie_conservee"])
    if par[("Fiat", "500e 2025")]["autonomie_conservee"]:
        raise SystemExit("Autonomie conservée inattendue (Fiat)")
    for cle, attendu in ((("Cadillac", "Vistiq Sport 2026"), "491"), (("BMW", "iX3 50 Drive 21po 2027"), "641"), (("Kia", "EV5 GT-Line 2RM 2027"), "457")):
        if par[cle]["autonomie_rncan"] != attendu:
            raise SystemExit("Autonomie RNCan inattendue : %s %s" % (cle, par[cle]["autonomie_rncan"]))
    if par[("Fiat", "500e 2025")]["autonomie_pdm"]:
        raise SystemExit("La Fiat hors série ne doit pas avoir d'autonomie PDM")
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
            25, Decimal("24.5"), 8, Decimal("27.4"), 8, Decimal("20.9"), 25, Decimal("2.1")):
        raise SystemExit("Moyennes A20 inattendues : %s" % (
            (a20["n"], a20["conso"], a20["n_froid"], a20["froid"], a20["n_doux"], a20["doux"], a20["n_ecart"], a20["ecart"]),))
    tous = [r["ecart_route_d"] for r in lignes if r["ecart_route_d"] is not None and not r["hors_serie"]]
    if len(tous) != 42 or _moyenne(tous) != Decimal("6.9"):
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


def _moins(texte):
    """Vrai signe moins pour l'affichage."""
    return texte.replace("-", "−")


def _pct(valeur, lang, signe=True):
    """Pourcentage arrondi à l'unité, pour les gros chiffres."""
    n = int(valeur.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    texte = _moins(("%+d" % n) if signe else str(n))
    return texte + (" %" if lang == "fr" else "%")


def comparables(lignes):
    """Essais qui ont une cote Route RNCan appariée, du plus froid au plus doux."""
    lst = [r for r in lignes if r["ecart_route_d"] is not None and r["temp_d"] is not None and not r["hors_serie"]]
    return sorted(lst, key=lambda r: (r["temp_d"], r["ecart_route_d"]))


def plages(lignes):
    """Écart moyen par plage de température, sur les essais comparables."""
    comp = comparables(lignes)
    defs = (
        ("froid", lambda t: t <= 0),
        ("frais", lambda t: 0 < t <= 10),
        ("doux", lambda t: t > 10),
    )
    sortie = []
    for cle, test in defs:
        groupe = [r for r in comp if test(r["temp_d"])]
        sortie.append((cle, len(groupe), _moyenne([r["ecart_route_d"] for r in groupe])))
    return sortie


def plages_conservee(lignes):
    """Autonomie conservée moyenne (autonomie validée PDM ÷ autonomie RNCan) par plage de température."""
    avec = [r for r in lignes if r["autonomie_conservee_d"] is not None and r["temp_d"] is not None and not r["hors_serie"]]
    defs = (("froid", lambda t: t <= 0), ("frais", lambda t: 0 < t <= 10), ("doux", lambda t: t > 10))
    sortie = []
    for cle, test in defs:
        groupe = [r for r in avec if test(r["temp_d"])]
        sortie.append((cle, len(groupe), _moyenne([r["autonomie_conservee_d"] for r in groupe])))
    return sortie


def texte_conservee(lignes, lang):
    (_, n1, m1), (_, n2, m2), (_, n3, m3) = plages_conservee(lignes)
    p1, p2, p3 = (_pct(m, lang, signe=False) for m in (m1, m2, m3))
    if lang == "fr":
        return (" Autonomie conservée = autonomie validée PDM ÷ autonomie RNCan. "
                "À 0 °C ou moins, elle est en moyenne de %s (%d essais) ; de 1 à 10 °C, de %s (%d essais) ; au-dessus de 10 °C, de %s (%d essais). "
                "Pour le Cadillac Vistiq, le guide donne 491 km (chargeur de 11,5 kW) et 483 km (19,2 kW) : on retient 491 km. "
                "L'autonomie RNCan combine ville et route, alors que le Défi se roule à vitesse d'autoroute.") % (p1, n1, p2, n2, p3, n3)
    return (" Range retained = PDM validated range ÷ NRCan range. "
            "At 0 °C or below it averages %s (%d runs); from 1 to 10 °C, %s (%d runs); above 10 °C, %s (%d runs). "
            "For the Cadillac Vistiq the guide gives 491 km (11.5 kW charger) and 483 km (19.2 kW); we use 491 km. "
            "NRCan's range blends city and highway driving, whereas the Challenge is driven at highway speed.") % (p1, n1, p2, n2, p3, n3)


def graphique(lignes, lang):
    """Nuage de points : température (x) et écart avec la cote Route (y)."""
    comp = comparables(lignes)
    W, H = 760, 380
    gauche, droite, haut, bas = 64, 20, 18, 56
    x0, x1 = -20, 25
    y0, y1 = -30, 50
    def X(t):
        return gauche + (float(t) - x0) / (x1 - x0) * (W - gauche - droite)
    def Y(e):
        return haut + (y1 - float(e)) / (y1 - y0) * (H - haut - bas)
    out = ['<svg class="nuage" viewBox="0 0 %d %d" role="img" aria-label="%s">' % (
        W, H, esc("Écart avec la cote Route de RNCan selon la température" if lang == "fr"
                  else "Gap versus the NRCan highway rating by temperature"))]
    for e in range(-30, 51, 10):
        classe = "zero" if e == 0 else "grille"
        out.append('<line class="%s" x1="%d" x2="%d" y1="%.1f" y2="%.1f"/>' % (classe, gauche, W - droite, Y(e), Y(e)))
        etiq = _moins("%+d" % e if e else "0")
        out.append('<text class="ax" x="%d" y="%.1f" text-anchor="end">%s</text>' % (gauche - 10, Y(e) + 4, etiq))
    for t in range(-20, 26, 5):
        out.append('<text class="ax" x="%.1f" y="%d" text-anchor="middle">%s</text>' % (X(t), H - bas + 22, _moins(str(t))))
    out.append('<line class="grille" x1="%.1f" x2="%.1f" y1="%d" y2="%d"/>' % (X(0), X(0), haut, H - bas))
    zero_lib = "= cote RNCan" if lang == "fr" else "= NRCan rating"
    out.append('<text class="ax zl" x="%d" y="%.1f" text-anchor="start">%s</text>' % (gauche + 8, Y(0) + 24, esc(zero_lib)))
    out.append('<text class="ax" x="%.1f" y="%d" text-anchor="middle">%s</text>' % (
        (gauche + W - droite) / 2, H - 8, "Température (°C)" if lang == "fr" else "Temperature (°C)"))
    for r in comp:
        cls = "pt froid" if r["temp_d"] <= 0 else ("pt frais" if r["temp_d"] <= 10 else "pt doux")
        if lang == "en":
            nom = "%s %s, %s °C: %s%%" % (r["constructeur"], r["modele"], _fmt_lang(r["temp_d"], lang), _signe(r["ecart_route_d"], lang))
        else:
            nom = "%s %s, %s °C : %s %%" % (r["constructeur"], r["modele"], _fmt_lang(r["temp_d"], lang), _signe(r["ecart_route_d"], lang))
        out.append('<circle class="%s" cx="%.1f" cy="%.1f" r="7"><title>%s</title></circle>' % (cls, X(r["temp_d"]), Y(r["ecart_route_d"]), esc(_moins(nom))))
    out.append("</svg>")
    return "\n".join(out)


def _sans_accent(texte):
    return "".join(c for c in unicodedata.normalize("NFD", texte) if unicodedata.category(c) != "Mn")


def tableau(lignes, lang):
    if lang == "fr":
        titres = ["Véhicule", "Temp.", "Mesuré", "Cote RNCan", "Écart", "Autonomie RNCan", "Autonomie validée PDM", "Conservée"]
        legende = "<span class=\"ordre-b\">Du plus froid au plus doux. </span><span class=\"ordre-m\">Par ordre alphabétique. </span>Température en °C, consommation et cote Route en kWh/100 km, autonomie en km. Conservée = autonomie validée PDM ÷ autonomie RNCan. Le tiret veut dire : pas de donnée correspondante au guide de RNCan."
    else:
        titres = ["Vehicle", "Temp.", "Measured", "NRCan rating", "Gap", "NRCan range", "PDM validated range", "Retained"]
        legende = "<span class=\"ordre-b\">Coldest first. </span><span class=\"ordre-m\">In alphabetical order. </span>Temperature in °C, consumption and highway rating in kWh/100 km, range in km. Retained = PDM validated range ÷ NRCan range. A dash means no matching data in the NRCan guide."
    entete = "".join('<th scope="col"%s>%s</th>' % ("" if i == 0 else ' class="num"', esc(t)) for i, t in enumerate(titres))
    corps = []
    tous = sorted(lignes, key=lambda r: (r["temp_d"] is None, r["temp_d"] if r["temp_d"] is not None else 0, r["conso_d"] or 0))
    alpha = {id(r): i for i, r in enumerate(sorted(lignes, key=lambda r: _sans_accent((r["constructeur"] + " " + r["modele"]).casefold())))}
    for r in tous:
        nom = _veh(r)
        if r["lien_fiche"]:
            href = "/en/results/%s/" % r["slug"] if lang == "en" else r["lien_fiche"]
            nom = '<a href="%s">%s</a>' % (esc(href), nom)
        if r["ecart_route_d"] is not None:
            ecart = _moins(_signe(r["ecart_route_d"], lang)) + ("\u00a0%" if lang == "fr" else "%")
            classe = "plus" if r["ecart_route_d"] > 0 else "moins"
            cote = _fmt_lang(r["cote_route_d"], lang)
        else:
            ecart, classe, cote = "\u2014", "vide", "\u2014"
        conso = _fmt_lang(r["conso_d"], lang) if r["conso_d"] is not None else r["conso"]
        pdm = _fmt_lang(r["autonomie_pdm_d"], lang) if r["autonomie_pdm_d"] is not None else "\u2014"
        rncan = _fmt_lang(r["autonomie_rncan_d"], lang) if r["autonomie_rncan_d"] is not None else "\u2014"
        if r["autonomie_conservee_d"] is not None:
            conservee = r["autonomie_conservee"] + ("\u00a0%" if lang == "fr" else "%")
        else:
            conservee = "\u2014"
        temp = _moins(_fmt_lang(r["temp_d"], lang)) if r["temp_d"] is not None else ""
        corps.append('<tr style="--o:%d"><th scope="row">%s</th><td class="num" data-l="%s">%s</td><td class="num" data-l="%s">%s</td><td class="num %s" data-l="%s">%s</td><td class="num %s ec" data-l="%s">%s</td><td class="num" data-l="%s">%s</td><td class="num pdm" data-l="%s">%s</td><td class="num" data-l="%s">%s</td></tr>' % (
            alpha[id(r)], nom, esc(titres[1]), esc(temp), esc(titres[2]), esc(conso), "vide" if classe == "vide" else "", esc(titres[3]), esc(cote),
            classe, esc(titres[4]), esc(ecart), esc(titres[5]), esc(rncan), esc(titres[6]), esc(pdm), esc(titres[7]), esc(conservee)))
    return """<div class="scroll" tabindex="0">
<table class="essais">
<caption>%s</caption>
<thead><tr>%s</tr></thead>
<tbody>
%s
</tbody>
</table>
</div>""" % (legende, entete, "\n".join(corps))


CSS = """
<style>
.article.donnees{max-width:900px}
.article.donnees .lede{font-size:clamp(18px,2vw,21px);line-height:1.55;color:var(--muted);margin:14px 0 0;max-width:46em}
.article.donnees .lede b{color:var(--text)}
.article.donnees .trio{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:30px 0 8px}
.article.donnees .stat{border:1px solid var(--line);background:var(--bg-2);border-radius:18px;padding:20px 22px}
.article.donnees .stat .t{font:700 12px/1.3 var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
.article.donnees .stat .n{display:block;font:400 clamp(44px,7vw,70px)/1 var(--display);margin:10px 0 6px}
.article.donnees .stat .s{font-size:14px;color:var(--muted)}
.article.donnees .stat.froid .n{color:var(--teal)}
.article.donnees .stat.frais .n{color:var(--accent-text)}
.article.donnees .stat.doux .n{color:var(--text)}
.article.donnees h2{margin-top:1.8em}
.article.donnees svg.nuage{width:100%;height:auto;display:block;margin:14px 0 6px}
.article.donnees .nuage text.ax{font:12px var(--mono);fill:var(--muted)}
.article.donnees .nuage text.zl{fill:var(--accent-text)}
.article.donnees .nuage line.grille{stroke:var(--line);stroke-width:1}
.article.donnees .nuage line.zero{stroke:var(--accent-text);stroke-width:1.5;stroke-dasharray:5 5}
.article.donnees .nuage .pt{stroke:var(--bg);stroke-width:2}
.article.donnees .nuage .pt.froid{fill:var(--teal)}
.article.donnees .nuage .pt.frais{fill:var(--yellow)}
.article.donnees .nuage .pt.doux{fill:var(--text)}
.article.donnees .scroll{overflow-x:auto;border:1px solid var(--line);border-radius:16px;margin:16px 0}
.article.donnees table.essais{display:table;width:100%;min-width:560px;border-collapse:collapse;margin:0}
.article.donnees table.essais caption{caption-side:top;text-align:left;padding:12px 14px;color:var(--muted);font-size:14px}
.article.donnees table.essais th,.article.donnees table.essais td{padding:9px 14px;border-top:1px solid var(--line);text-align:left}
.article.donnees table.essais thead th{font:700 12px/1.3 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.article.donnees table.essais .num{text-align:right;font-family:var(--mono);font-size:14px;white-space:nowrap}
.article.donnees table.essais td.plus{color:var(--accent-text)}
.article.donnees table.essais td.vide{color:var(--muted)}
.article.donnees table.essais tbody th{min-width:12em;font-weight:600}
.article.donnees .ordre-m{display:none}
.article.donnees .petit{font-size:15px;color:var(--muted);line-height:1.6}
.article.donnees .liens{display:flex;flex-wrap:wrap;gap:12px;margin:22px 0 0}
@media(max-width:640px){
.article.donnees .trio{grid-template-columns:1fr}
.article.donnees .scroll{overflow:visible;border:0;border-radius:0}
.article.donnees table.essais{display:block;width:100%;min-width:0}
.article.donnees table.essais tbody{display:flex;flex-direction:column;width:100%}
.article.donnees table.essais tr{order:var(--o)}
.article.donnees .ordre-b{display:none}
.article.donnees .ordre-m{display:inline}
.article.donnees table.essais caption{display:block;padding:0 0 10px}
.article.donnees table.essais thead{display:none}
.article.donnees table.essais tr{display:grid;grid-template-columns:repeat(3,1fr);gap:10px 12px;border:1px solid var(--line);background:var(--bg-2);border-radius:16px;padding:14px 16px;margin:0 0 12px}
.article.donnees table.essais tbody th{grid-column:1/-1;min-width:0;padding:0;border:0;font-size:17px}
.article.donnees table.essais td{display:block;padding:0;border:0;text-align:left;white-space:normal}
.article.donnees table.essais td::before{content:attr(data-l);display:block;font:700 10px/1.3 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin-bottom:2px}
.article.donnees table.essais td.num{font-size:16px;text-align:left}
.article.donnees table.essais td.pdm{font-size:18px}
.article.donnees .nuage text.ax{font-size:21px}
.article.donnees .nuage .pt{r:11px}
}
</style>
"""


def contenu(lignes, lang):
    comp = comparables(lignes)
    n = len(comp)
    moyenne = _moyenne([r["ecart_route_d"] for r in comp])
    froid, frais, doux = plages(lignes)
    csv_href = "/en/data/500-km-challenge.csv" if lang == "en" else "/donnees/defi-500-km.csv"
    accueil = "/en/" if lang == "en" else "/"
    if lang == "fr":
        nom_accueil = "Accueil"
        eyebrow = "Défi 500 km"
        h1 = "Nos mesures face à la cote de RNCan"
        lede = ("On a comparé ce qu'on a mesuré sur la route à la cote Route de Ressources naturelles Canada. "
                "En moyenne, nos essais consomment <b>%s de plus</b> que la cote. "
                "Mais l'écart dépend surtout de la température.") % _pct(moyenne, lang, signe=False)
        etiquettes = {"froid": "0 °C ou moins", "frais": "1 à 10 °C", "doux": "Plus de 10 °C"}
        sous = "écart moyen · %d essais"
        h_nuage = "Un essai, un point"
        intro_nuage = ("Plus il fait froid, plus on s'éloigne de la cote. La ligne pointillée, c'est la cote RNCan : "
                       "au-dessus, on a consommé plus qu'elle ; en dessous, moins.")
        h_tab = "Les %d essais" % len(lignes)
        lire = ("Écart = (consommation mesurée − cote Route) ÷ cote Route. Un écart positif veut dire qu'on a consommé plus que la cote. "
                "Chaque essai est un seul trajet, dans les conditions du jour. "
                "Les chiffres et le nuage de points ne comptent que les essais dont le modèle, l'année et la version correspondent à une ligne du guide de RNCan : "
                "%d essais sur %d. Quand le guide propose plusieurs versions, on a pris la plus petite jante ou la version de base. "
                "La Nissan Ariya 2023 est comparée à l'Ariya 2024 du guide. "
                "La Fiat 500e 2025 est hors série : sa consommation est approximative, et elle n'a ni écart ni autonomie. "
                "Autonomie validée PDM = capacité de batterie utilisable ÷ consommation mesurée × 100, moins 2 %% de marge.") % (n, len(lignes))
        source = ('Cotes : <a href="%s">Ressources naturelles Canada</a>, %s, colonne « Route (kWh/100 km) », '
                  "reprises sous la Licence du gouvernement ouvert. "
                  "Les cotes 2027 (BMW iX3, Kia EV5, Chevrolet Bolt) viennent de l'<a href=\"https://fcr-ccc.nrcan-rncan.gc.ca/fr/Search\">outil de recherche des cotes de consommation</a> de RNCan, consulté le 9 décembre 2026. "
                  "La cote Route de RNCan mélange l'autoroute et la route rurale.") % (esc(NRCAN_URL), esc(NRCAN_TITRE))
        b_res, href_res = "Tous les résultats", "/resultats/"
        b_meth, href_meth = "Notre méthode", "/methodologie/"
        b_csv = "Télécharger le CSV"
    else:
        nom_accueil = "Home"
        eyebrow = "500 km Challenge"
        h1 = "Our measurements versus the NRCan rating"
        lede = ("We compared what we measured on the road with the Natural Resources Canada highway rating. "
                "On average, our runs use <b>%s more</b> than the rating. "
                "But the gap depends mostly on temperature.") % _pct(moyenne, lang, signe=False)
        etiquettes = {"froid": "0 °C or below", "frais": "1 to 10 °C", "doux": "Above 10 °C"}
        sous = "average gap · %d runs"
        h_nuage = "One run, one dot"
        intro_nuage = ("The colder it gets, the further we drift from the rating. The dashed line is the NRCan rating: "
                       "above it, we used more than the rating; below it, less.")
        h_tab = "All %d runs" % len(lignes)
        lire = ("Gap = (measured consumption − highway rating) ÷ highway rating. A positive gap means we used more than the rating. "
                "Each run is a single trip, in the conditions of the day. "
                "The figures and the dot chart only count runs whose model, year and trim match a row of the NRCan guide: "
                "%d of %d runs. When the guide lists several versions, we took the smallest wheels or the base version. "
                "The 2023 Nissan Ariya is compared with the guide's 2024 Ariya. "
                "The 2025 Fiat 500e is outside the series: its consumption is approximate, and it has no gap or range. "
                "PDM validated range = usable battery capacity ÷ measured consumption × 100, minus a 2%% margin.") % (n, len(lignes))
        titre_rncan = NRCAN_TITRE.replace(
            "Véhicules électriques à batterie 2012-2026",
            "Véhicules électriques à batterie 2012-2026 (Battery electric vehicles, 2012-2026)",
            1)
        source = ('Ratings: <a href="%s">Natural Resources Canada</a>, %s, “Route (kWh/100 km)” column, '
                  "reused under the Open Government Licence. "
                  "The 2027 ratings (BMW iX3, Kia EV5, Chevrolet Bolt) come from NRCan's <a href=\"https://fcr-ccc.nrcan-rncan.gc.ca/en/Search\">fuel consumption ratings search tool</a>, consulted on December 9, 2026. "
                  "NRCan's highway rating blends highway and rural driving.") % (esc(NRCAN_URL), esc(titre_rncan))
        b_res, href_res = "All results", "/en/results/"
        b_meth, href_meth = "Our method", "/en/methodology/"
        b_csv = "Download the CSV"
    lire += texte_conservee(lignes, lang)
    cartes = "".join(
        '<div class="stat %s"><span class="t">%s</span><span class="n">%s</span><span class="s">%s</span></div>' % (
            cle, esc(etiquettes[cle]), esc(_pct(moy, lang)), esc(sous % k))
        for cle, k, moy in (froid, frais, doux))
    return CSS + """<main>
  <article class="wrap article donnees">
    <p><a href="%s">%s</a></p>
    <span class="eyebrow">%s</span>
    <h1>%s</h1>
    <p class="lede">%s</p>
    <div class="trio">%s</div>
    <h2>%s</h2>
    <p class="petit">%s</p>
    %s
    <h2>%s</h2>
    %s
    <p class="petit">%s</p>
    <p class="petit">%s</p>
    <div class="liens">
      <a class="btn btn-yellow" href="%s">%s</a>
      <a class="btn btn-line" href="%s">%s</a>
      <a class="btn btn-line" href="%s">%s</a>
    </div>
  </article>
</main>
""" % (
        esc(accueil), esc(nom_accueil), esc(eyebrow), esc(h1), lede, cartes,
        esc(h_nuage), esc(intro_nuage), graphique(lignes, lang),
        esc(h_tab), tableau(lignes, lang), esc(lire), source,
        esc(href_res), esc(b_res), esc(href_meth), esc(b_meth), esc(csv_href), esc(b_csv))


def _compte_trajets(lignes):
    ordre, comptes = [], {}
    for r in lignes:
        if r["trajet"] not in comptes:
            ordre.append(r["trajet"])
            comptes[r["trajet"]] = 0
        comptes[r["trajet"]] += 1
    return [(nom, comptes[nom]) for nom in ordre]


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
            ("Autonomie validée PDM", "km", "Capacité de batterie utilisable divisée par la consommation mesurée, fois 100, moins 2 % de marge."),
            ("Autonomie RNCan", "km", "Distance estimée du guide sur une charge complète."),
            ("Autonomie conservée", "%", "Autonomie validée PDM divisée par l'autonomie RNCan, fois 100."),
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
            ("PDM validated range", "km", "Usable battery capacity divided by measured consumption, times 100, minus a 2% margin."),
            ("NRCan range", "km", "The guide's estimated distance on a full charge."),
            ("Range retained", "%", "PDM validated range divided by the NRCan range, times 100."),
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
