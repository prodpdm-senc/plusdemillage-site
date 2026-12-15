#!/usr/bin/env python3
"""Régénère simulateur/data/rncan.js : cotes RNCan + coefficients Road Load de l'EPA.

Sources
  - RNCan : data/nrcan-vehicules-electriques-a-batterie-2012-2026.csv (tenu à jour par scripts/maj_rncan.py).
  - Lignes 2027 « outil » : reprises telles quelles de l'ancien rncan.js (l'outil de recherche de RNCan
    n'est pas encore automatisé), avec leurs coefficients recalculés.
  - EPA : fichiers « Data on Cars used for Testing Fuel Economy » (epa.gov), un par année modèle.
    Coefficients cibles A (lbf), B (lbf/mph), C (lbf/mph²) et masse d'essai (lb) des essais à l'électricité.

Règle (retrouvée en comparant avec le fichier de novembre 2026 : 923 lignes sur 923 identiques) :
  pour un véhicule EPA (année + marque + modèle), A, B, C et la masse sont la MOYENNE des essais à l'électricité.

Appariement RNCan -> EPA : même marque, noms de modèle comparés par mots (jantes comprises), année identique
ou antérieure (l'EPA reporte souvent un essai d'une année à l'autre). `q` est un indice de correspondance
(1,4 = nom identique la même année ; sous 0,7 le simulateur affiche « correspondance approximative »).

Usage
  python3 simulateur/scripts/build_rncan.py                       # écrit simulateur/data/rncan.js
  python3 simulateur/scripts/build_rncan.py --compare             # compare avec le fichier actuel, n'écrit rien
  python3 simulateur/scripts/build_rncan.py --compare --recalculer  # idem en refaisant tous les appariements
Par défaut les appariements déjà présents dans rncan.js sont conservés ; seules les lignes sans coefficients
(nouveaux véhicules, 2027) sont appariées.
Dépendance : openpyxl (pip install openpyxl).
"""
import argparse
import collections
import csv
import datetime
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

SIM = Path(__file__).resolve().parent.parent
ROOT = SIM.parent
CSV_RNCAN = ROOT / "data" / "nrcan-vehicules-electriques-a-batterie-2012-2026.csv"
SORTIE = SIM / "data" / "rncan.js"
EPA_PAGE = "https://www.epa.gov/compliance-and-fuel-economy-data/data-cars-used-testing-fuel-economy"
ANNEE_MIN = 2012
SEUIL_Q = 0.35

CATEGORIES = {
    "Minicompacte": "Minicompact", "Sous-compacte": "Subcompact", "Compacte": "Compact",
    "Intermédiaire": "Mid-size", "Grande berline": "Full-size", "Deux places": "Two-seater",
    "Familiale : petite": "Station wagon: Small", "Familiale : intermédiaire": "Station wagon: Mid-size",
    "Véhicule utilitaire sport : petit": "Sport utility vehicle: Small",
    "Véhicule utilitaire sport : ordinaire": "Sport utility vehicle: Standard",
    "Camionnette : petite": "Pickup truck: Small", "Camionnette : ordinaire": "Pickup truck: Standard",
    "Fourgonnette": "Minivan", "Fourgonnette : passagers": "Van: Passenger", "Fourgonnette : cargo": "Van: Cargo",
}


def curl(url, sortie=None):
    cmd = ["curl", "-sS", "-L", "-m", "180", "-A", "Mozilla/5.0 plusdemillage-build-rncan"]
    cmd += ["-o", str(sortie), url] if sortie else [url]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise SystemExit("Échec du téléchargement %s : %s" % (url, r.stderr.decode("utf-8", "replace").strip()))
    return r.stdout


def telecharger_epa(cache):
    """Un fichier par année modèle (2012 -> dernière publiée), gardé dans `cache`."""
    cache.mkdir(parents=True, exist_ok=True)
    page = curl(EPA_PAGE).decode("utf-8", "replace")
    liens = {}
    for url in re.findall(r'href="(https://www\.epa\.gov/[^"]*\.(?:xlsx|csv))"', page):
        m = re.search(r"/(\d\d)[-_]?(?:tstcar|testcar)", url)
        if m and 12 <= int(m.group(1)) <= 40:
            liens.setdefault(2000 + int(m.group(1)), url)       # la plus récente en premier sur la page
    if not liens:
        raise SystemExit("Aucun fichier EPA trouvé sur la page : la structure a peut-être changé")
    fichiers = []
    for annee in sorted(liens):
        if annee < ANNEE_MIN:
            continue
        f = cache / ("%d%s" % (annee, Path(liens[annee]).suffix))
        if not f.exists() or f.stat().st_size < 100000:
            curl(liens[annee], f)
        fichiers.append((annee, f))
    return fichiers


def lire_epa(fichiers):
    """Retourne {(année, marque, modèle): [(A, B, C, etw), ...]} pour les essais à l'électricité."""
    import openpyxl
    groupes = collections.defaultdict(list)

    def nombre(x):
        try:
            return float(x)
        except (TypeError, ValueError):
            return None

    for annee, f in fichiers:
        if f.suffix == ".csv":
            lecteur = csv.reader(open(f, encoding="latin-1", newline=""))
            entete = next(lecteur)
            lignes = (dict(zip(entete, r)) for r in lecteur)
        else:
            wb = openpyxl.load_workbook(f, read_only=True)
            it = wb[wb.sheetnames[0]].iter_rows(values_only=True)
            entete = list(next(it))
            lignes = (dict(zip(entete, r)) for r in it)
        for r in lignes:
            if str(r.get("Test Fuel Type Description")) != "Electricity":
                continue
            a, b, c, w = (nombre(r.get(k)) for k in ("Target Coef A (lbf)", "Target Coef B (lbf/mph)",
                                                     "Target Coef C (lbf/mph**2)", "Equivalent Test Weight (lbs.)"))
            if None in (a, b, c, w):
                continue
            cle = (annee, str(r["Represented Test Veh Make"]).strip(), str(r["Represented Test Veh Model"]).strip())
            groupes[cle].append((a, b, c, w))
    return groupes


# --- appariement ---------------------------------------------------------------------------------
MOTS_VIDES = {"wheels", "wheel", "tires", "tire", "the", "electric", "all", "season", "summer", "winter"}
MARQUES = {"mercedes": "mercedes", "mercedesbenz": "mercedes", "vw": "volkswagen", "mini": "mini"}


def sans_accent(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def mots(s):
    s = sans_accent(str(s)).lower()
    roues = ["w" + n for n in re.findall(r'(\d\d)\s*(?:"|\'\'|in\b|inch|-inch)', s)]   # jantes : « 19" », « 19in »
    s = re.sub(r'(\d\d)\s*(?:"|\'\'|in\b|inch|-inch)', " ", s)
    out = []
    for m in re.findall(r"[a-z]+|[0-9]+", s):          # « eDrive35 » = « edrive » + « 35 »
        m = MARQUES.get(m, m)
        if m not in MOTS_VIDES:
            out.append(m)
    return out + roues


def marque_cle(s):
    return mots(s)[:1]


def score(rn_modele, epa_modele, marque_mots):
    a = [m for m in mots(rn_modele) if m not in marque_mots]
    b = [m for m in mots(epa_modele) if m not in marque_mots]
    if not a or not b:
        return 0.0
    sa, sb = set(a), set(b)
    # le premier mot du modèle (« ix3 », « i4 », « model ») doit se retrouver tel quel de l'autre côté :
    # sinon « iX3 » (2027) s'apparierait à « iX » (2025), un autre véhicule
    mots_a = re.findall(r"[a-z0-9]+", sans_accent(str(rn_modele)).lower())
    mots_b = re.findall(r"[a-z0-9]+", sans_accent(str(epa_modele)).lower())
    ma = [m for m in mots_a if MARQUES.get(m, m) not in marque_mots and m not in MOTS_VIDES]
    mb = [m for m in mots_b if MARQUES.get(m, m) not in marque_mots and m not in MOTS_VIDES]
    if ma and mb and ma[0] not in mb and mb[0] not in ma:
        return 0.0
    j = len(sa & sb) / len(sa | sb)
    if sb <= sa:
        j = max(j, 0.6)                              # le nom de l'EPA est entièrement dans celui de RNCan
    ra = {m for m in sa if re.fullmatch(r"w\d\d", m)}
    rb = {m for m in sb if re.fullmatch(r"w\d\d", m)}
    if ra and rb and ra != rb:
        j *= 0.3                                    # jantes différentes : autre variante
    na = {m for m in sa if m.isdigit()}
    nb = {m for m in sb if m.isdigit()}
    if na and nb and not (na & nb):
        j *= 0.4                                    # « Ioniq 5 » contre « Ioniq 6 », « eDrive 35 » contre « 40 »
    if a == b:
        j += 0.4                                    # noms identiques
    return j


def indexer(groupes):
    par_marque = collections.defaultdict(list)
    for (annee, marque, modele), essais in groupes.items():
        par_marque[tuple(marque_cle(marque))].append((annee, marque, modele, essais))
    return par_marque


def apparier(annee, marque, modele, par_marque):
    cles = tuple(marque_cle(marque))
    candidats = par_marque.get(cles, [])
    if not candidats:
        return None
    mm = set(mots(marque))
    meilleur = None
    for (a, mq, md, essais) in candidats:
        dy = annee - a
        if dy < -1 or dy > 3:
            continue
        s = score(modele, md, mm | set(mots(mq)))
        if s <= 0:
            continue
        q = s - 0.04 * abs(dy)
        if meilleur is None or q > meilleur[0] + 1e-9 or (abs(q - meilleur[0]) < 1e-9 and a > meilleur[1]):
            meilleur = (q, a, mq, md, essais)
    if not meilleur or meilleur[0] < SEUIL_Q:
        return None
    q, a, mq, md, essais = meilleur
    n = len(essais)
    moy = [sum(e[i] for e in essais) / n for i in range(4)]
    return {"A": round(moy[0], 2), "B": round(moy[1], 4), "C": round(moy[2], 5), "etw": round(moy[3], 1),
            "epa": "EPA %d %s %s" % (a, mq, md), "q": round(q, 2)}


# --- lignes RNCan --------------------------------------------------------------------------------
def nombre(x):
    x = (x or "").strip()
    return float(x) if x else None


def lignes_rncan():
    rows = []
    for c in csv.DictReader(open(CSV_RNCAN, encoding="utf-8-sig")):
        cat = c["Catégorie de véhicule"].strip()
        rows.append({
            "year": int(c["Année modèle"]), "make": c["Marque"].strip(), "model": c["Modèle"].strip(),
            "cls": CATEGORIES.get(cat, cat), "kw": nombre(c["Moteur (kW)"]),
            "city": nombre(c["Ville (kWh/100 km)"]), "hwy": nombre(c["Route (kWh/100 km)"]),
            "comb": nombre(c["Combinée (kWh/100 km)"]), "range": nombre(c["Autonomie (km)"]),
            "l2h": nombre(c["Temps de recharge (h)"]), "src": "csv"})
    return rows


def lire_actuel():
    if not SORTIE.exists():
        return {}
    t = SORTIE.read_text(encoding="utf-8")
    return json.loads(t[t.index("{"):t.rindex("}") + 1])


def construire(cache, recalculer=False):
    """Par défaut, un véhicule déjà apparié dans le rncan.js actuel GARDE ses coefficients (ils ont servi aux
    mesures et aux articles) ; seules les lignes sans coefficients sont appariées. `recalculer` refait tout."""
    groupes = lire_epa(telecharger_epa(cache))
    par_marque = indexer(groupes)
    actuel = lire_actuel()
    anciens = {(r["year"], r["make"], r["model"]): r["rl"] for r in actuel.get("rows", []) if "rl" in r}
    lignes = lignes_rncan() + [r for r in actuel.get("rows", []) if r.get("src") == "outil"]
    sans = []
    for r in lignes:
        r.pop("rl", None)
        garde = None if recalculer else anciens.get((r["year"], r["make"], r["model"]))
        rl = garde or apparier(r["year"], r["make"], r["model"], par_marque)
        if rl:
            r["rl"] = rl
        else:
            sans.append(r)
    return lignes, sans, len(groupes)


def comparer(nouveau, ancien):
    anc = {(r["year"], r["make"], r["model"]): r for r in ancien.get("rows", [])}
    mem = diff_label = diff_val = perdus = gagnes = 0
    ex = collections.defaultdict(list)
    for r in nouveau:
        a = anc.get((r["year"], r["make"], r["model"]))
        if a is None:
            continue
        if "rl" in a and "rl" not in r:
            perdus += 1; ex["perdus"].append("%s %s %s" % (r["year"], r["make"], r["model"]))
        elif "rl" not in a and "rl" in r:
            gagnes += 1; ex["gagnes"].append("%s %s %s -> %s (q %s)" % (r["year"], r["make"], r["model"], r["rl"]["epa"], r["rl"]["q"]))
        elif "rl" in a and "rl" in r:
            x, y = a["rl"], r["rl"]
            if x["epa"] != y["epa"]:
                diff_label += 1; ex["label"].append("%s %s %s: %s (q %s) -> %s (q %s)" % (r["year"], r["make"], r["model"], x["epa"], x["q"], y["epa"], y["q"]))
            elif any(abs(x[k] - y[k]) > t for k, t in (("A", 0.02), ("B", 0.0006), ("C", 0.00006), ("etw", 0.6))):
                diff_val += 1; ex["valeurs"].append("%s %s %s: %s -> %s" % (r["year"], r["make"], r["model"], {k: x[k] for k in "ABC"}, {k: y[k] for k in "ABC"}))
            else:
                mem += 1
    return mem, diff_label, diff_val, perdus, gagnes, ex


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--compare", action="store_true", help="compare avec le fichier actuel, n'écrit rien")
    ap.add_argument("--recalculer", action="store_true", help="refait tous les appariements (sinon : garde ceux du fichier actuel)")
    ap.add_argument("--cache", default=str(SIM / "data" / ".epa_cache"), help="dossier des fichiers EPA téléchargés")
    args = ap.parse_args()
    lignes, sans, n_epa = construire(Path(args.cache), args.recalculer)
    ancien = lire_actuel()
    avec = sum(1 for r in lignes if "rl" in r)
    print("EPA : %d véhicules électriques ; RNCan : %d lignes dont %d avec coefficients, %d sans" % (n_epa, len(lignes), avec, len(sans)))
    mem, dl, dv, perdus, gagnes, ex = comparer(lignes, ancien)
    print("Par rapport au fichier actuel : identiques %d | autre véhicule EPA %d | mêmes véhicules, valeurs différentes %d | perdus %d | gagnés %d"
          % (mem, dl, dv, perdus, gagnes))
    if args.compare:
        for k in ("label", "valeurs", "perdus", "gagnes"):
            for e in ex[k][:int(30)]:
                print("  [%s] %s" % (k, e))
        return
    contenu = {"file": "rncan_bev.csv + outil RNCan 2027 + EPA Road Load", "loaded": datetime.date.today().isoformat(), "rows": lignes}
    SORTIE.write_text("window.RNCAN = " + json.dumps(contenu, ensure_ascii=False) + ";\n", encoding="utf-8")
    print("Écrit :", SORTIE)


if __name__ == "__main__":
    sys.exit(main())
