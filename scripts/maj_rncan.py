"""Récupère le fichier ouvert « Véhicules électriques à batterie » de RNCan.

Cherche la ressource CSV française la plus récente du jeu de données
« Cotes de consommation de carburant » (portail de données ouvertes du Canada).
Si elle diffère de data/nrcan-vehicules-electriques-a-batterie-2012-2026.csv,
le fichier est remplacé et data/nrcan-source.json (titre, date, lien) est mis à jour.

Sortie : « CHANGEMENT » ou « AUCUN CHANGEMENT » sur la dernière ligne.
Utilise curl (comme simulateur/scripts/build_route.py), aucune dépendance Python.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAQUET = "98f1a129-f628-4ce4-b24d-6f16bf24dd64"
API = "https://open.canada.ca/data/api/action/package_show?id=" + PAQUET
CSV_LOCAL = ROOT / "data" / "nrcan-vehicules-electriques-a-batterie-2012-2026.csv"
SOURCE = ROOT / "data" / "nrcan-source.json"
PAGE = "https://ouvert.canada.ca/data/fr/dataset/" + PAQUET


def curl(url):
    r = subprocess.run(["curl", "-sS", "-L", "-m", "120", "-A", "plusdemillage-maj-rncan", url],
                       capture_output=True)
    if r.returncode != 0 or not r.stdout:
        raise SystemExit("Échec du téléchargement : %s (%s)" % (url, r.stderr.decode("utf-8", "replace").strip()))
    return r.stdout


def ressource_recente(paquet):
    """Ressource CSV française des véhicules électriques à batterie, la plus récente."""
    candidates = []
    for r in paquet["resources"]:
        url = r.get("url") or ""
        if "vehicules-electriques-a-batterie" not in url or not url.lower().endswith(".csv"):
            continue
        nom = r.get("name")
        nom = nom.get("fr") or nom.get("en") if isinstance(nom, dict) else (nom or "")
        m = re.search(r"(\d{4})-(\d{4})\s*\((\d{4}-\d{2}-\d{2})\)", nom)
        cle = (int(m.group(2)), m.group(3)) if m else (0, "")
        candidates.append((cle, nom, url, m.group(3) if m else ""))
    if not candidates:
        raise SystemExit("Aucune ressource CSV « véhicules électriques à batterie » trouvée")
    return max(candidates)


def main():
    paquet = json.loads(curl(API))["result"]
    _, nom, url, date = ressource_recente(paquet)
    nouveau = curl(url)
    try:
        texte = nouveau.decode("utf-8-sig")
    except UnicodeDecodeError:
        texte = nouveau.decode("cp1252")  # le fichier de RNCan est publié en Windows-1252
    if "Marque" not in texte[:400]:
        raise SystemExit("Le fichier téléchargé ne ressemble pas au guide de RNCan")
    lignes = texte.count("\n")
    if lignes < 500:
        raise SystemExit("Fichier trop court (%d lignes) : on ne remplace rien" % lignes)
    ancien = CSV_LOCAL.read_text(encoding="utf-8-sig") if CSV_LOCAL.exists() else ""
    norm = lambda t: t.replace("\r\n", "\n").lstrip("\ufeff")
    titre = re.sub(r"\s+", " ", nom).strip() or "Véhicules électriques à batterie"
    meta = {"titre": titre, "date": date, "url": PAGE, "fichier": url}
    if norm(texte) == norm(ancien):
        print("Même fichier que dans le dépôt (%s)." % titre)
        print("AUCUN CHANGEMENT")
        return
    # le dépôt garde le fichier en UTF-8 (lu ainsi par donnees_defi.py)
    CSV_LOCAL.write_text(norm(texte), encoding="utf-8", newline="\r\n")  # comme la copie du dépôt
    SOURCE.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Nouveau fichier : %s (%d lignes)" % (titre, lignes))
    print("CHANGEMENT")


if __name__ == "__main__":
    sys.exit(main())
