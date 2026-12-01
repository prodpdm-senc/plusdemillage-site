#!/usr/bin/env python3
"""Génère un brouillon d'article avec l'API de xAI (Grok).

Variables d'environnement :
  XAI_API_KEY  clé d'API (secret du dépôt, obligatoire)
  XAI_MODEL    nom du modèle (variable du dépôt ; sinon « grok-4 »)
  SUJET        sujet de l'article (obligatoire)
  CONSIGNES    faits et angle fournis par l'équipe (facultatif)

Écrit posts/AAAA-MM-JJ-slug.md, post_path.txt et pr_body.md.
Le script ne publie rien : le fichier passe par une pull request.
"""
import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

API = "https://api.x.ai/v1/chat/completions"
FLAG = "[À VÉRIFIER]"

SYSTEM = """Tu écris des brouillons pour Plus de Millage, une chaîne YouTube et un balado québécois sur les véhicules électriques, animés par deux ingénieurs passionnés, Alex (ingénieur mécanique) et Gabriel.
Ton : clair, précis, français québécois, une pointe d'humour, jamais de jargon sans l'expliquer. Texte à la première personne du pluriel (« on »).

Règles strictes :
- N'invente jamais un chiffre, un prix, une date, une citation, une spécification ni une anecdote personnelle. Utilise seulement les faits fournis dans la demande.
- Tout fait chiffré ou technique qui ne vient pas des faits fournis doit être suivi de %(flag)s.
- Pas de superlatifs publicitaires, pas de promesse de performance.
- Entre 500 et 800 mots, avec des intertitres en Markdown (##) et un court paragraphe d'ouverture.
- Si aucun fait n'est fourni, écris un plan détaillé et signale ce qu'il faut vérifier.

Réponds uniquement par un objet JSON, sans texte autour :
{"titre": "...", "resume": "une phrase de 160 caractères maximum", "corps": "texte en Markdown"}
""" % {"flag": FLAG}


def slugify(texte):
    texte = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    texte = re.sub(r"[^a-zA-Z0-9]+", "-", texte).strip("-").lower()
    return texte[:60].strip("-") or "article"


def appeler_grok(cle, modele, sujet, consignes):
    faits = consignes.strip() or "(aucun fait fourni)"
    charge = {
        "model": modele,
        "temperature": 0.4,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": "Sujet : %s\n\nFaits et consignes de l'équipe :\n%s" % (sujet, faits)},
        ],
    }
    requete = urllib.request.Request(
        API,
        data=json.dumps(charge).encode("utf-8"),
        headers={"Authorization": "Bearer " + cle,
                 "Content-Type": "application/json",
                 "User-Agent": "plusdemillage-site/1.0"},
    )
    try:
        with urllib.request.urlopen(requete, timeout=240) as reponse:
            return json.load(reponse)["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        sys.exit("Erreur de l'API xAI (%s) : %s" % (e.code, e.read().decode("utf-8", "replace")[:500]))


def lire_json(texte):
    texte = re.sub(r"^```(?:json)?\s*|\s*```$", "", texte.strip())
    try:
        return json.loads(texte)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", texte, re.S)
        if not m:
            sys.exit("Réponse de Grok illisible (pas de JSON).")
        return json.loads(m.group(0))


def une_ligne(texte):
    return " ".join(str(texte).split()).replace('"', "'")


def main():
    cle = os.environ.get("XAI_API_KEY", "").strip()
    sujet = os.environ.get("SUJET", "").strip()
    if not cle:
        sys.exit("Secret XAI_API_KEY absent : Settings → Secrets and variables → Actions.")
    if not sujet:
        sys.exit("Le sujet est obligatoire.")
    modele = os.environ.get("XAI_MODEL", "").strip() or "grok-4"

    donnees = lire_json(appeler_grok(cle, modele, sujet, os.environ.get("CONSIGNES", "")))
    titre = une_ligne(donnees.get("titre", sujet))
    resume = une_ligne(donnees.get("resume", ""))[:200]
    corps = str(donnees.get("corps", "")).strip()
    if len(corps) < 200:
        sys.exit("Le brouillon reçu est trop court : rien n'a été écrit.")

    aujourdhui = date.today().isoformat()
    chemin = Path("posts") / ("%s-%s.md" % (aujourdhui, slugify(titre)))
    if chemin.exists():
        sys.exit("%s existe déjà : rien n'a été écrit." % chemin)
    chemin.parent.mkdir(exist_ok=True)
    chemin.write_text(
        "---\ntitre: %s\ndate: %s\nauteur: Plus de Millage\nresume: %s\nia: true\n---\n\n%s\n"
        % (titre, aujourdhui, resume, corps), encoding="utf-8")

    nb = corps.count(FLAG)
    Path("post_path.txt").write_text(str(chemin), encoding="utf-8")
    Path("pr_body.md").write_text(
        "Brouillon généré par Grok (modèle `%s`) à partir du sujet :\n\n> %s\n\n"
        "## À faire avant de fusionner\n\n"
        "- [ ] Relire tout le texte et le réécrire à votre voix (anecdotes, humour, opinions).\n"
        "- [ ] Vérifier chaque chiffre et chaque fait. **%d** repère(s) `%s` à régler : "
        "tant qu'il en reste un, l'article n'est pas publié.\n"
        "- [ ] Retirer `ia: true` de l'en-tête si vous ne voulez pas la mention « rédigé avec l'aide de l'IA ».\n"
        "- [ ] Fusionner : le site se reconstruit tout seul.\n"
        % (modele, sujet.replace("\n", " "), nb, FLAG), encoding="utf-8")
    print("Brouillon écrit : %s (%d repère(s) à vérifier)" % (chemin, nb))


if __name__ == "__main__":
    main()
