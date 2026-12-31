"""Page « Résultats du Défi 500 km » et fiches d'essai.

Le tableau officiel est data/tableau-defi-500km.csv (liste fournie par Alex,
Tableau_defi_500km). Il remplace le Google Sheet. La Fiat 500e 2025 est hors
série : elle a une fiche, mais elle n'entre pas dans le classement.
"""
import csv
import io
import json
import re
import unicodedata
from html import escape as esc
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SHEET_ID = "1vO2s7QtLIV5pxcJDFrbUe3bgFumtiEtT"
URL_CSV = "https://docs.google.com/spreadsheets/d/%s/gviz/tq?tqx=out:csv" % SHEET_ID
URL_VUE = "https://docs.google.com/spreadsheets/d/%s/edit" % SHEET_ID
COPIE = ROOT / "data" / "resultats.json"
OFFICIEL = ROOT / "data" / "tableau-defi-500km.csv"
NOTE_ETOILE = "marqué * dans le tableau source"

# clé interne -> (titre de colonne dans le fichier, ...) ; l'ordre ici = l'ordre d'affichage du tableau
COLONNES = ["constructeur", "modele", "saison", "temps_total", "recharges", "temps_recharge", "conso",
            "temp", "vmoy", "vmoy_recharge", "batterie", "pmax", "trajet", "note"]
ENTETES_SOURCE = {
    "Constructeur": "constructeur", "Modèle": "modele", "Saison": "saison", "Temps total": "temps_total",
    "Recharges": "recharges", "Temps recharge": "temps_recharge", "Consommation (kWh/100km)": "conso",
    "Temp. °C": "temp", "Vitesse moy. (km/h)": "vmoy", "Vmoy. + recharge (km/h)": "vmoy_recharge",
    "Capacité batterie (kWh)": "batterie", "Pmax recharge (kW)": "pmax", "Trajet": "trajet",
    "Note du producteur": "note",
}

BLOC_OFFICIEL = "A20 MTL-QC"

TEXTES = {
    "fr": {
        "titre": "Résultats du Défi 500 km",
        "desc": "Tous les véhicules testés au Défi 500 km de Plus de Millage : temps total, recharges, consommation et conditions de chaque essai.",
        "lead": "Chaque véhicule du tableau officiel du Défi 500 km, avec les mesures prises par Alex sur la route. La Fiat 500e 2025 est hors série : elle est sous le classement et n'entre dans aucune moyenne.",
        "tous": "Tous", "ete": "Été", "hiver": "Hiver", "a20": "A20 MTL-QC", "autres": "Autres trajets",
        "hint_a20": "Liste officielle du Défi 500 km : même trajet pour tous, classée par temps total, du plus rapide au plus lent.",
        "hint_autres": "Autres trajets (401 en Ontario, 403, A-10 / A-20…) : ils ne se comparent pas à la liste officielle. Classés par temps total.",
        "cherche": "Chercher un véhicule…",
        "compte": "%d véhicules", "aucun": "Aucun véhicule ne correspond.",
        "vehicule": "Véhicule", "saison": "Saison pneus", "temps_total": "Temps total", "recharges": "Recharges",
        "temps_recharge": "Temps de recharge", "conso": "Conso (kWh/100 km)", "temp": "Temp. (°C)",
        "vmoy": "Vitesse moy. (km/h)", "vmoy_recharge": "Vitesse moy. avec recharge (km/h)",
        "batterie": "Batterie (kWh)", "pmax": "Pmax recharge (kW)", "trajet": "Trajet", "note": "Note",
        "notes_titre": "Pour bien lire le tableau",
        "notes": ["Le temps total comprend la conduite et les recharges.",
                  "La température, la saison et le trajet varient d’un essai à l’autre : comparez avec prudence.",
                  "S/O : non applicable (aucune recharge nécessaire).",
                  "Un astérisque sur le trajet est marqué * dans le tableau source. Il est conservé tel quel, sans autre interprétation.",
                  "La Fiat 500e 2025 est hors série. Sa consommation est approximative. Elle n'entre pas dans le classement."],
        "source": "Mesures et CSV", "retour": "← Tous nos outils", "mis_a_jour": "Données en lecture seule.",
        "hors_titre": "Hors série",
        "hors_texte": "La Fiat 500e 2025 est affichée à part. Elle n'entre pas dans le classement. Sa consommation, notée ≈19 kWh/100 km, est approximative.",
        "methode": "Méthodologie du Défi 500 km", "methode_href": "/methodologie/",
        "donnees": "Mesures détaillées", "donnees_href": "/donnees/",
        "so": "S/O", "defi": "Défi 500 km", "classement": "Classé par temps total, du plus rapide au plus lent.",
        "ete_val": "Été", "hiver_val": "Hiver",
        "constructeur": "Constructeur", "modele": "Modèle",
        "h1_suffixe": "Résultats du Défi 500 km",
        "lead_fiche": "Mesures prises par Alex pour le %s au Défi 500 km.",
        "h_mesures": "Mesures", "h_note": "Note", "h_liens": "Liens",
        "h_autres": "Autres essais", "h_marque": "Même constructeur", "h_saison": "Même saison",
        "voir_tous": "Voir tous les résultats", "lien_tous": "Tous les résultats",
        "lien_sim": "Simulateur Défi 500 km", "lien_video": "Vidéo YouTube",
        "note_etoile": NOTE_ETOILE,
    },
    "en": {
        "titre": "500 km Challenge results",
        "desc": "Every vehicle tested in the Plus de Millage 500 km Challenge: total time, charging stops, consumption and the conditions of each run.",
        "lead": "Every vehicle in the official 500 km Challenge table, with the readings Alex took on the road. The 2025 Fiat 500e is outside the series: it sits below the ranking and is left out of every average.",
        "tous": "All", "ete": "Summer", "hiver": "Winter", "a20": "A20 MTL-QC", "autres": "Other routes",
        "hint_a20": "Official 500 km Challenge list: same route for every vehicle, ranked by total time, fastest to slowest.",
        "hint_autres": "Other routes (401 in Ontario, 403, A-10 / A-20…): they are not comparable with the official list. Ranked by total time.",
        "cherche": "Search a vehicle…",
        "compte": "%d vehicles", "aucun": "No vehicle matches.",
        "vehicule": "Vehicle", "saison": "Tire season", "temps_total": "Total time", "recharges": "Charging stops",
        "temps_recharge": "Charging time", "conso": "Consumption (kWh/100 km)", "temp": "Temp. (°C)",
        "vmoy": "Avg. speed (km/h)", "vmoy_recharge": "Avg. speed incl. charging (km/h)",
        "batterie": "Battery (kWh)", "pmax": "Peak charge (kW)", "trajet": "Route", "note": "Note",
        "notes_titre": "How to read the table",
        "notes": ["Total time includes driving and charging.",
                  "Temperature, season and route differ from one run to the next: compare with care.",
                  "N/A: not applicable (no charging stop needed).",
                  "An asterisk on the route is marked * in the source table. It is kept as written, with no further reading.",
                  "The 2025 Fiat 500e is outside the series. Its consumption is approximate. It is not in the ranking."],
        "source": "Measurements and CSV", "retour": "← All our tools", "mis_a_jour": "Read-only data.",
        "hors_titre": "Outside the series",
        "hors_texte": "The 2025 Fiat 500e is shown apart. It is not in the ranking. Its consumption, written ≈19 kWh/100 km, is approximate.",
        "methode": "500 km Challenge methodology", "methode_href": "/en/methodology/",
        "donnees": "Detailed measurements", "donnees_href": "/en/data/",
        "so": "N/A", "defi": "500 km Challenge", "classement": "Ranked by total time, fastest to slowest.",
        "ete_val": "Summer", "hiver_val": "Winter",
        "constructeur": "Make", "modele": "Model",
        "h1_suffixe": "500 km Challenge results",
        "lead_fiche": "Readings Alex took on the road for the %s in the 500 km Challenge.",
        "h_mesures": "Readings", "h_note": "Note", "h_liens": "Links",
        "h_autres": "Other runs", "h_marque": "Same make", "h_saison": "Same season",
        "voir_tous": "See all results", "lien_tous": "All results",
        "lien_sim": "500 km Challenge Simulator", "lien_video": "YouTube video",
        "note_etoile": "marked * in the source table",
    },
}


def _minutes(t):
    m = re.match(r"^\s*(\d+)\s*h\s*(\d+)?\s*$", t or "")
    return int(m.group(1)) * 60 + int(m.group(2) or 0) if m else None


def _heure(t):
    """'0h9' -> '0h09' ; '0' -> '0h00'."""
    t = (t or "").strip()
    if t == "0":
        return "0h00"
    m = re.match(r"^(\d+)h(\d+)$", t)
    return "%sh%02d" % (m.group(1), int(m.group(2))) if m else t


def _separer_marque(nom):
    """Polestar2, Polestar3 et Polestar4 sont écrits sans espace dans le tableau officiel."""
    if nom.startswith("Polestar") and len(nom) > 8 and nom[8].isdigit():
        return "Polestar", nom[8:].strip()
    marque, _, reste = nom.partition(" ")
    return marque, reste


def charger_tableau():
    """Les 43 lignes du tableau officiel, dans l'ordre du fichier."""
    if not OFFICIEL.exists():
        raise FileNotFoundError(OFFICIEL)
    sortie = []
    with OFFICIEL.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            nom = row["Vehicule"].strip()
            constructeur, modele = _separer_marque(nom)
            trajet = row["Route"].strip()
            bloc = row["Bloc"].strip()
            d = {
                "vehicule": nom,
                "constructeur": constructeur,
                "modele": modele,
                "saison": row["Saison pneus"].strip(),
                "batterie": row["Capacite batterie kWh"].strip(),
                "pmax": row["Pmax kW"].strip(),
                "recharges": row["Nb recharges"].strip(),
                "temps_recharge": row["Temps recharge"].strip(),
                "vmoy": row["Vitesse moy"].strip(),
                "vmoy_recharge": row["Vmoy+recharge"].strip(),
                "conso": row["Conso kWh/100km"].strip(),
                "temps_total": row["Temps total"].strip(),
                "temp": row["Temp ext"].strip(),
                "trajet": trajet,
                "bloc": bloc,
                "note": NOTE_ETOILE if trajet.endswith("*") else "",
                "hors_serie": bloc.startswith("hors serie"),
            }
            d["minutes"] = _minutes(d["temps_total"])
            sortie.append(d)
    if len(sortie) != 43:
        raise ValueError("le tableau officiel doit contenir 43 lignes, pas %d" % len(sortie))
    COPIE.parent.mkdir(exist_ok=True)
    COPIE.write_text(json.dumps(sortie, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return sortie


def charger_resultats():
    """Essais du classement. La Fiat hors série n'y est pas."""
    return [d for d in charger_tableau() if not d["hors_serie"]]


def completer_articles(essais, trouves, articles, lang):
    """Le récit du Kia EV5 porte les mêmes chiffres, sans répéter le nom de finition dans le titre."""
    base = "/en/blog/" if lang == "en" else "/blog/"
    for d in essais:
        if not d.get("modele", "").startswith("EV5"):
            continue
        if trouves.get(d.get("slug")):
            continue
        for a in articles:
            if a["slug"] != "defi-500-km-le-kia-ev5-boucle-le-trajet-en-5-h-05":
                continue
            trouves[d["slug"]].append({
                "slug": a["slug"],
                "titre": a["meta"]["titre"],
                "href": "%s%s/" % (base, a["slug"]),
            })
    return trouves


def note_affichee(d, t):
    """La note d'astérisque est stockée en français ; la page anglaise la traduit."""
    note = d.get("note") or ""
    if note == NOTE_ETOILE:
        return t["note_etoile"]
    return note


def _lignes_note(lignes, t):
    """Copie les lignes dont la note change de langue, pour le tableau réaffiché en JS."""
    if t["note_etoile"] == NOTE_ETOILE:
        return lignes
    sortie = []
    for d in lignes:
        if d.get("note") == NOTE_ETOILE:
            copie = dict(d)
            copie["note"] = t["note_etoile"]
            sortie.append(copie)
        else:
            sortie.append(d)
    return sortie


def _cellule_valeur(cle, d, t):
    v = d.get(cle, "")
    if cle in ("pmax", "temps_recharge") and v.upper() in ("S/O", ""):
        return t["so"]
    if cle == "temps_recharge" and v == "0h00":
        return t["so"]
    if cle == "saison":
        return t["hiver_val"] if v.lower().startswith("h") else t["ete_val"]
    return v


def _ligne_html(rang, d, t, base):
    saison = "hiver" if d["saison"].lower().startswith("h") else "ete"
    nom = '<span class="mk">%s</span><b>%s</b>' % (esc(d["constructeur"]), esc(d["modele"]))
    slug = d.get("slug") or ""
    if slug:
        nom = '<a href="%s%s/">%s</a>' % (esc(base), esc(slug), nom)
    cellules = ['<td class="rk">%d</td>' % rang, '<th scope="row" class="veh">%s</th>' % nom,
                '<td><span class="pill %s">%s</span></td>' % (saison, esc(_cellule_valeur("saison", d, t)))]
    for cle in ("temps_total", "recharges", "temps_recharge", "conso", "temp", "vmoy", "vmoy_recharge", "batterie", "pmax"):
        cellules.append('<td class="num%s">%s</td>' % (" tt" if cle == "temps_total" else "", esc(_cellule_valeur(cle, d, t))))
    cellules.append('<td class="txt">%s</td>' % esc(d["trajet"]))
    cellules.append('<td class="txt note">%s</td>' % esc(note_affichee(d, t)))
    return '<tr data-s="%s" data-q="%s">%s</tr>' % (
        saison, esc((d["constructeur"] + " " + d["modele"]).lower()), "".join(cellules))


CSS = """
<style>
.res{padding:clamp(40px,7vw,88px) 0 clamp(56px,8vw,104px)}
.res .back{display:block;width:fit-content;margin-bottom:22px;color:var(--muted);font-weight:600;font-size:15px}
.res .back:hover{color:var(--accent-text)}
.res h1{font-size:clamp(40px,6.4vw,76px);margin:12px 0 18px}
.res .lead{color:var(--muted);max-width:44em;font-size:18px}
.res .bar{display:flex;flex-wrap:wrap;gap:12px 16px;align-items:center;margin:34px 0 14px}
.res .seg{display:inline-flex;border:1.5px solid var(--line);border-radius:999px;padding:3px;background:var(--bg-2)}
.res .seg button{font:700 14px/1 var(--body);color:var(--muted);background:none;border:0;padding:10px 18px;border-radius:999px;cursor:pointer}
.res .seg button[aria-pressed="true"]{background:var(--yellow);color:#0d0d0d}
.res .search{flex:1 1 220px;max-width:340px;font:500 15px/1 var(--body);color:var(--text);background:var(--bg-2);border:1.5px solid var(--line);border-radius:999px;padding:13px 18px}
.res .search:focus{outline:2px solid var(--teal);outline-offset:2px}
.res .count{margin-left:auto;font:700 13px var(--mono);color:var(--accent-text);letter-spacing:.06em}
.res .hint{color:var(--muted);font-size:14px;margin-bottom:12px}
.res .scroll{overflow-x:auto;border:1px solid var(--line);border-radius:20px;background:var(--bg-2)}
.res table{border-collapse:separate;border-spacing:0;width:100%;min-width:1180px;font-size:15px}
.res thead th{position:sticky;top:0;text-align:right;white-space:nowrap;padding:14px 14px;font:700 12px/1.2 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--muted);background:var(--bg-2);border-bottom:1px solid var(--line);cursor:pointer;user-select:none}
.res thead th.l{text-align:left}
.res thead th:hover{color:var(--accent-text)}
.res thead th[aria-sort="ascending"]::after{content:" ▲";color:var(--accent-text)}
.res thead th[aria-sort="descending"]::after{content:" ▼";color:var(--accent-text)}
.res tbody td,.res tbody th{padding:13px 14px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap;font-weight:500}
.res tbody tr:last-child td,.res tbody tr:last-child th{border-bottom:0}
.res tbody tr:hover td,.res tbody tr:hover th{background:color-mix(in srgb,var(--yellow) 6%,var(--bg-2))}
.res td.rk{font:700 13px var(--mono);color:var(--muted);text-align:center;width:46px}
.res th.veh{text-align:left;position:sticky;left:0;background:var(--bg-2);min-width:230px}
.res th.veh .mk{display:block;font:700 11px/1 var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--muted);margin-bottom:4px}
.res th.veh b{font-weight:700}
.res th.veh a{color:inherit;text-decoration:none}
.res th.veh a:hover b,.res th.veh a:focus-visible b{text-decoration:underline;text-underline-offset:3px}
.res th.veh a:focus-visible{outline:2px solid var(--teal);outline-offset:2px}
.res td.num{font-family:var(--mono);font-size:14px}
.res td.tt{font-weight:500;color:var(--accent-text);font-size:15px}
.res td.txt{text-align:left;color:var(--muted);font-size:14px}
.res td.note{white-space:normal;min-width:220px}
.res .pill{display:inline-block;font:700 12px/1 var(--mono);padding:6px 10px;border-radius:999px;letter-spacing:.04em}
.res .pill.ete{background:color-mix(in srgb,var(--yellow) 22%,transparent);color:var(--accent-text)}
.res .pill.hiver{background:color-mix(in srgb,var(--teal) 20%,transparent);color:var(--teal)}
.res .vide{padding:36px;text-align:center;color:var(--muted)}
.res .notes{margin-top:34px;max-width:46em}
.res .notes h2{font-size:26px;margin-bottom:12px}
.res .notes ul{color:var(--muted);padding-left:1.2em;display:grid;gap:6px}
.res .src{margin-top:26px}
@media (max-width:640px){.res .count{margin-left:0;width:100%}.res .search{max-width:none}}
</style>
"""

JS = r"""
<script>
(function(){
  var CFG = JSON.parse(document.getElementById("res-cfg").textContent);
  var T = CFG.t, tbody = document.querySelector(".res tbody"), table = document.querySelector(".res table");
  var count = document.querySelector(".res .count"), search = document.querySelector(".res .search");
  var vide = document.querySelector(".res .vide");
  var data = CFG.rows, season = "all", route = "a20", sortKey = "minutes", sortDir = 1;
  var hint = document.getElementById("route-hint");
  var ORDER = ["rk","veh","saison","temps_total","recharges","temps_recharge","conso","temp","vmoy","vmoy_recharge","batterie","pmax","trajet","note"];
  function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
  function isW(d){return /^h/i.test(d.saison)}
  function val(k,d){
    var v = d[k] == null ? "" : d[k];
    if ((k==="pmax"||k==="temps_recharge") && (!v || /^s\/o$/i.test(v))) return T.so;
    if (k==="temps_recharge" && v==="0h00") return T.so;
    return v;
  }
  function num(k,d){
    var v = d[k];
    if (k==="minutes") return d.minutes==null ? Infinity : d.minutes;
    if (k==="temps_total"||k==="temps_recharge"){var m=/^(\d+)h(\d+)$/.exec(v||"");return m?(+m[1])*60+(+m[2]):-1}
    var f = parseFloat(String(v).replace(",","."));
    return isNaN(f) ? -Infinity : f;
  }
  function cle(d){
    return ["constructeur","modele","saison","temps_total","temp","conso","recharges","batterie","pmax","vmoy","note","trajet"].map(function(k){return d[k]||"";}).join("|");
  }
  var slugs = {};
  CFG.rows.forEach(function(d){ if (d.slug) slugs[cle(d)] = d.slug; });
  function veh(d){
    var inner = '<span class="mk">'+esc(d.constructeur)+'</span><b>'+esc(d.modele)+'</b>';
    return d.slug ? '<a href="'+esc(CFG.base+d.slug+'/')+'">'+inner+'</a>' : inner;
  }
  function row(i,d){
    var s = isW(d) ? "hiver" : "ete";
    var h = '<tr data-s="'+s+'"><td class="rk">'+(i+1)+'</td>'
      + '<th scope="row" class="veh">'+veh(d)+'</th>'
      + '<td><span class="pill '+s+'">'+(s==="hiver"?T.hiver:T.ete)+'</span></td>';
    ["temps_total","recharges","temps_recharge","conso","temp","vmoy","vmoy_recharge","batterie","pmax"].forEach(function(k){
      h += '<td class="num'+(k==="temps_total"?" tt":"")+'">'+esc(val(k,d))+'</td>';});
    return h + '<td class="txt">'+esc(d.trajet)+'</td><td class="txt note">'+esc(d.note)+'</td></tr>';
  }
  function render(){
    var q = search.value.trim().toLowerCase();
    var list = data.filter(function(d){
      if (season==="hiver" && !isW(d)) return false;
      if (season==="ete" && isW(d)) return false;
      if ((d.bloc==="A20 MTL-QC") !== (route==="a20")) return false;
      return !q || (d.constructeur+" "+d.modele).toLowerCase().indexOf(q) > -1;
    });
    list.sort(function(a,b){
      if (sortKey==="modele") return sortDir * (a.constructeur+a.modele).localeCompare(b.constructeur+b.modele, "fr");
      if (sortKey==="saison") return sortDir * (isW(a)-isW(b));
      if (sortKey==="trajet"||sortKey==="note") return sortDir * String(a[sortKey]).localeCompare(String(b[sortKey]), "fr");
      return sortDir * (num(sortKey,a) - num(sortKey,b));
    });
    tbody.innerHTML = list.map(function(d,i){return row(i,d)}).join("");
    count.textContent = T.compte.replace("%d", list.length);
    vide.hidden = list.length > 0;
    hint.textContent = route==="a20" ? T.hint_a20 : T.hint_autres;
    document.querySelectorAll(".res .seg button[data-s]").forEach(function(x){x.setAttribute("aria-pressed", x.dataset.s===season)});
    document.querySelectorAll(".res .seg button[data-r]").forEach(function(x){x.setAttribute("aria-pressed", x.dataset.r===route)});
    try { history.replaceState(null, "", "#" + route + (season==="all" ? "" : "-" + season)); } catch(e) {}
  }
  function lireHash(){
    var m = /^#(a20|autres|other)(?:-(ete|hiver|summer|winter))?$/.exec(location.hash);
    if (m) { route = m[1]==="other" ? "autres" : m[1]; season = {summer:"ete", winter:"hiver"}[m[2]] || m[2] || "all"; }
  }
  document.querySelectorAll(".res .seg button").forEach(function(b){
    b.addEventListener("click", function(){
      if (b.dataset.s) season = b.dataset.s; else route = b.dataset.r;
      render();
    });
  });
  window.addEventListener("hashchange", function(){ lireHash(); render(); });
  search.addEventListener("input", render);
  table.querySelectorAll("thead th[data-k]").forEach(function(th){
    th.addEventListener("click", function(){
      var k = th.dataset.k === "temps_total" ? "minutes" : th.dataset.k;
      if (sortKey===k) sortDir = -sortDir; else { sortKey = k; sortDir = th.dataset.dir ? +th.dataset.dir : 1; }
      table.querySelectorAll("thead th").forEach(function(x){x.removeAttribute("aria-sort")});
      th.setAttribute("aria-sort", sortDir>0 ? "ascending" : "descending");
      render();
    });
  });
  lireHash();
  render();
})();
</script>
"""


def contenu_page(lang, lignes, hors=None):
    t = TEXTES[lang]
    th = lambda cle, libelle, cls="", direction="": '<th scope="col" class="%s" data-k="%s"%s>%s</th>' % (
        cls, cle, (' data-dir="%s"' % direction) if direction else "", esc(libelle))
    entetes = ('<th scope="col" class="l" data-k="rk" style="text-align:center">#</th>'
               + th("modele", t["vehicule"], "l")
               + th("saison", t["saison"], "l")
               + "".join(th(c, t[c], "", "1" if c in ("temps_total", "recharges", "temps_recharge", "conso") else "-1")
                         for c in ("temps_total", "recharges", "temps_recharge", "conso", "temp", "vmoy", "vmoy_recharge", "batterie", "pmax"))
               + th("trajet", t["trajet"], "l") + th("note", t["note"], "l"))
    base = base_fiches(lang)
    # La vue par défaut est la liste officielle (A20 MTL-QC) ; le JS affiche les autres trajets sur demande.
    visibles = [d for d in lignes if d["bloc"] == BLOC_OFFICIEL]
    corps = "\n".join(_ligne_html(i + 1, d, t, base) for i, d in enumerate(visibles))
    cfg = {"url": URL_CSV, "base": base, "t": {k: t[k] for k in ("tous", "ete", "hiver", "compte", "so", "hint_a20", "hint_autres")},
           "rows": _lignes_note(lignes, t), "heads": ENTETES_SOURCE, "cols": len(COLONNES)}
    cfg_json = json.dumps(cfg, ensure_ascii=False).replace("</", "<\\/")
    accueil = "/en/" if lang == "en" else "/"
    notes = "".join("<li>%s</li>" % esc(n) for n in t["notes"])
    return CSS + """<main>
  <section class="res">
    <div class="wrap">
      <a class="back" href="%(accueil)s#outils">%(retour)s</a>
      <a class="back" href="%(methode_href)s">%(methode)s</a>
      <a class="back" href="%(donnees_href)s">%(donnees)s</a>
      <span class="eyebrow">%(defi)s</span>
      <h1>%(titre)s</h1>
      <p class="lead">%(lead)s</p>
      <div class="bar">
        <div class="seg" role="group" aria-label="%(saison)s">
          <button type="button" data-s="all" aria-pressed="true">%(tous)s</button>
          <button type="button" data-s="ete" aria-pressed="false">%(ete)s</button>
          <button type="button" data-s="hiver" aria-pressed="false">%(hiver)s</button>
        </div>
        <div class="seg" role="group" aria-label="%(trajet)s">
          <button type="button" data-r="a20" aria-pressed="true">%(a20)s</button>
          <button type="button" data-r="autres" aria-pressed="false">%(autres)s</button>
        </div>
        <input class="search" type="search" placeholder="%(cherche)s" aria-label="%(cherche)s">
        <span class="count" aria-live="polite">%(compte)s</span>
      </div>
      <p class="hint" id="route-hint">%(hint)s</p>
      <div class="scroll" tabindex="0">
        <table>
          <thead><tr>%(entetes)s</tr></thead>
          <tbody>
%(corps)s
          </tbody>
        </table>
        <p class="vide" hidden>%(aucun)s</p>
      </div>
      %(hors)s
      <div class="notes">
        <h2>%(notes_titre)s</h2>
        <ul>%(notes)s</ul>
      </div>
      <p class="src"><a class="btn btn-line" href="%(url_vue)s">%(source)s</a></p>
    </div>
  </section>
</main>
<script type="application/json" id="res-cfg">%(cfg)s</script>
%(js)s""" % {
        "accueil": accueil, "retour": esc(t["retour"]), "methode": esc(t["methode"]), "methode_href": esc(t["methode_href"]),
        "donnees": esc(t["donnees"]), "donnees_href": esc(t["donnees_href"]),
        "defi": esc(t["defi"]), "titre": esc(t["titre"]), "lead": esc(t["lead"]),
        "saison": esc(t["saison"]), "tous": esc(t["tous"]), "ete": esc(t["ete"]), "hiver": esc(t["hiver"]),
        "cherche": esc(t["cherche"]), "compte": esc(t["compte"] % len(visibles)), "hint": esc(t["hint_a20"]),
        "trajet": esc(t["trajet"]), "a20": esc(t["a20"]), "autres": esc(t["autres"]),
        "entetes": entetes, "corps": corps, "aucun": esc(t["aucun"]), "notes_titre": esc(t["notes_titre"]),
        "notes": notes, "url_vue": t["donnees_href"], "source": esc(t["source"]),
        "hors": _bloc_hors(lang, hors or [], base), "cfg": cfg_json, "js": JS}


def _bloc_hors(lang, hors, base):
    if not hors:
        return ""
    t = TEXTES[lang]
    corps = "\n".join(_ligne_html(i + 1, d, t, base) for i, d in enumerate(hors))
    return """<h2>%s</h2>
      <p class="hint">%s</p>
      <div class="scroll" tabindex="0">
        <table>
          <tbody>
%s
          </tbody>
        </table>
      </div>""" % (esc(t["hors_titre"]), esc(t["hors_texte"]), corps)


# ---------------------------------------------------------------- fiches d'essai
# Un essai = une page. Le slug reprend le constructeur, le modèle et la saison.
# Si deux lignes produisent le même slug, le temps total (puis un numéro) les distingue.
STOP_MODELE = {
    "awd", "rwd", "fwd", "xle", "sport", "land", "touring", "sv", "se", "max",
    "pack", "dual", "motor", "platinium", "platinum", "4wt", "po", "rs", "ev",
}
CLES_MESURE = ["saison", "trajet", "temps_total", "recharges", "temps_recharge", "conso",
               "temp", "vmoy", "vmoy_recharge", "batterie", "pmax", "note"]
JETON_COURT = re.compile(r"^(?:ev\d+|i\d+|ex\d+|r1[a-z])$")


def _sans_accent(texte):
    return "".join(c for c in unicodedata.normalize("NFD", texte or "") if unicodedata.category(c) != "Mn")


def _mots(texte):
    return re.findall(r"[a-z0-9]+", _sans_accent(texte).lower())


def slug_morceau(texte):
    return "-".join(_mots(texte))


def base_fiches(lang):
    return "/en/results/" if lang == "en" else "/resultats/"


def _saison_slug(saison):
    return "hiver" if (saison or "").lower().startswith("h") else "ete"


def slug_essai(d):
    morceaux = [slug_morceau(d.get("constructeur", "")), slug_morceau(d.get("modele", "")),
                _saison_slug(d.get("saison", ""))]
    return "-".join(p for p in morceaux if p) or "essai"


def attribuer_slugs(lignes):
    """Ajoute une clé slug stable. N'écrit rien dans le fichier de données."""
    vus = set()
    for d in lignes:
        base = slug_essai(d)
        slug = base
        i = 2
        while slug in vus:
            temps = slug_morceau(d.get("temps_total") or "")
            candidat = "%s-%s" % (base, temps) if temps else ""
            slug = candidat if candidat and candidat not in vus else "%s-%d" % (base, i)
            i += 1
        vus.add(slug)
        d["slug"] = slug
    return lignes


def nom_vehicule(d):
    return ("%s %s" % (d.get("constructeur", ""), d.get("modele", ""))).strip()


def titre_fiche(d, lang):
    return "%s — %s" % (nom_vehicule(d), TEXTES[lang]["h1_suffixe"])


def _fragment_recharges(valeur, lang):
    if not re.fullmatch(r"\d+", valeur or ""):
        return ""
    n = int(valeur)
    if lang == "en":
        return "%d charging stop%s" % (n, "" if n == 1 else "s")
    return "%d recharge%s" % (n, "" if n == 1 else "s")


def description_fiche(d, lang):
    """Phrase factuelle, uniquement à partir des champs de l'essai."""
    t = TEXTES[lang]
    saison = _cellule_valeur("saison", d, t).lower()
    details = []
    if d.get("temps_total"):
        details.append("%s %s" % ("total time" if lang == "en" else "temps total", d["temps_total"]))
    recharges = _fragment_recharges(str(d.get("recharges", "")), lang)
    if recharges:
        details.append(recharges)
    if d.get("conso"):
        details.append("%s kWh/100 km" % d["conso"])
    if str(d.get("temp", "")).strip() != "":
        details.append("%s °C" % d["temp"])
    detail = ", ".join(details)
    if lang == "en":
        phrase = "%s in the 500 km Challenge (%s)" % (nom_vehicule(d), saison)
        sep = ": "
    else:
        phrase = "%s au Défi 500 km (%s)" % (nom_vehicule(d), saison)
        sep = " : "
    return ("%s%s%s." % (phrase, sep, detail)) if detail else (phrase + ".")


def url_video(d):
    """URL YouTube seulement si elle est déjà écrite dans les champs de l'essai."""
    for valeur in d.values():
        if not isinstance(valeur, str):
            continue
        m = re.search(r"https?://(?:www\.)?(?:youtube\.com/watch\?[^\s]*v=|youtu\.be/)[\w-]+", valeur)
        if m:
            return m.group(0)
    return ""


def mesures_affichees(d, lang, avec_identite=True):
    """Paires (libellé, valeur) déjà affichées dans le tableau. Les champs vides sont omis."""
    t = TEXTES[lang]
    lignes = []
    if avec_identite:
        for cle in ("constructeur", "modele"):
            if d.get(cle):
                lignes.append((t[cle], d[cle]))
    for cle in CLES_MESURE:
        brut = d.get(cle, "")
        if brut is None or str(brut).strip() == "":
            continue
        if cle == "note":
            valeur = note_affichee(d, t)
        elif cle in ("saison", "pmax", "temps_recharge"):
            valeur = _cellule_valeur(cle, d, t)
        else:
            valeur = str(brut)
        if str(valeur).strip() == "":
            continue
        lignes.append((t[cle], valeur))
    return lignes


def essais_lies(d, lignes):
    """Autres essais réels : même constructeur, puis la même saison (les plus proches en temps)."""
    marque = [x for x in lignes if x.get("slug") != d.get("slug") and x.get("constructeur") == d.get("constructeur")]
    marque.sort(key=lambda x: (x.get("minutes") is None, x.get("minutes") or 0))
    deja = {x["slug"] for x in marque}
    saison = [x for x in lignes if x.get("slug") != d.get("slug") and x.get("saison") == d.get("saison")
              and x.get("slug") not in deja]
    saison.sort(key=lambda x: abs((x.get("minutes") or 0) - (d.get("minutes") or 0)))
    return {"marque": marque, "saison": saison[:4]}


def _jetons_modele(modele):
    jetons = []
    for mot in _mots(modele):
        if re.fullmatch(r"20\d{2}|19\d{2}", mot) or mot in STOP_MODELE or re.fullmatch(r"\d+po", mot):
            continue
        if len(mot) >= 3 or JETON_COURT.fullmatch(mot) or (len(mot) == 2 and mot.isalpha()):
            jetons.append(mot)
    return jetons


def _contient_jeton(jeton, mots, compact):
    if JETON_COURT.fullmatch(jeton):
        return jeton in compact
    if len(jeton) <= 3:
        return jeton in mots
    return jeton in compact


def article_correspond(essai, article):
    """Vrai seulement si le titre de l'article nomme ce modèle et le Défi 500 km."""
    titre = article.get("meta", {}).get("titre", "")
    blob = "%s %s" % (titre, article.get("slug", ""))
    mots = _mots(blob)
    compact = "".join(mots)
    if "500" not in compact or not any(k in compact for k in ("km", "defi", "challenge")):
        return False
    constructeur = _mots(essai.get("constructeur", ""))
    if not constructeur or not all(_contient_jeton(m, mots, compact) for m in constructeur):
        return False
    jetons = _jetons_modele(essai.get("modele", ""))
    if not jetons or not all(_contient_jeton(j, mots, compact) for j in jetons):
        return False
    annees_modele = set(re.findall(r"20\d{2}|19\d{2}", essai.get("modele", "")))
    annees_titre = set(re.findall(r"20\d{2}|19\d{2}", titre))
    if annees_modele and annees_titre and annees_modele.isdisjoint(annees_titre):
        return False
    hiver = (essai.get("saison") or "").lower().startswith("h")
    mots_set = set(mots)
    mention_hiver = "hiver" in mots_set or "winter" in mots_set
    mention_ete = "ete" in mots_set or "summer" in mots_set
    if hiver and mention_ete and not mention_hiver:
        return False
    if not hiver and mention_hiver and not mention_ete:
        return False
    ouverture = " ".join(_mots((article.get("corps") or "")[:900]))
    if any(p in ouverture for p in ("pas le defi 500", "pas un defi 500", "not the 500 km", "not a 500 km")):
        return False
    return True


def articles_pour(lignes, articles, lang):
    """slug d'essai -> articles du dépôt dont le titre correspond vraiment."""
    base = "/en/blog/" if lang == "en" else "/blog/"
    trouvés = {d["slug"]: [] for d in lignes}
    for d in lignes:
        for a in articles:
            if article_correspond(d, a):
                trouvés[d["slug"]].append({
                    "slug": a["slug"],
                    "titre": a["meta"]["titre"],
                    "href": "%s%s/" % (base, a["slug"]),
                })
    return trouvés


def _li_essai(d, lang, base):
    t = TEXTES[lang]
    detail = []
    if d.get("temps_total"):
        detail.append(d["temps_total"])
    saison = _cellule_valeur("saison", d, t)
    if saison:
        detail.append(saison)
    texte = nom_vehicule(d)
    if detail:
        texte += " — " + " · ".join(detail)
    return '<li><a href="%s%s/">%s</a></li>' % (esc(base), esc(d["slug"]), esc(texte))


FICHE_CSS = """
<style>
.fiche .crumbs{color:var(--muted);font-weight:600;font-size:15px}
.fiche .crumbs a{color:var(--muted);text-decoration:none}
.fiche .crumbs a:hover,.fiche .crumbs a:focus-visible{color:var(--accent-text)}
.fiche .lead{color:var(--muted);font-size:18px}
.fiche h1{overflow-wrap:anywhere}
.fiche table{display:table;width:100%;min-width:0}
.fiche th,.fiche td{white-space:normal}
.fiche th{font:700 13px var(--mono);letter-spacing:.04em;text-transform:uppercase;color:var(--muted);width:46%}
.fiche td{font-family:var(--mono)}
.fiche .links{list-style:none;padding:0;display:flex;flex-wrap:wrap;gap:10px}
.fiche .links li{margin:0}
@media (max-width:640px){
  .fiche table,.fiche tbody,.fiche tr,.fiche th,.fiche td{display:block;width:100%}
  .fiche th{border-bottom:0;padding-bottom:2px}
  .fiche td{padding-top:2px}
}
</style>
"""


def contenu_fiche(lang, essai, lies, articles, simulateur):
    t = TEXTES[lang]
    base = base_fiches(lang)
    accueil = "/en/" if lang == "en" else "/"
    nom = nom_vehicule(essai)
    index = base + ("" if essai.get("bloc") == BLOC_OFFICIEL else "#autres")
    lignes = []
    for libelle, valeur in mesures_affichees(essai, lang):
        lignes.append("<tr><th scope=\"row\">%s</th><td>%s</td></tr>" % (esc(libelle), esc(valeur)))
    tableau = "<table>\n<tbody>\n%s\n</tbody>\n</table>" % "\n".join(lignes)
    liens = [
        (index, t["lien_tous"], False),
        (t["methode_href"], t["methode"], False),
        (simulateur, t["lien_sim"], True),
    ]
    video = url_video(essai)
    if video:
        liens.append((video, t["lien_video"], True))
    for article in articles:
        liens.append((article["href"], article["titre"], False))
    liens_html = []
    for href, libelle, externe in liens:
        rel = ' rel="noopener"' if externe else ""
        liens_html.append('<li><a class="btn btn-line" href="%s"%s>%s</a></li>' % (esc(href), rel, esc(libelle)))
    blocs = []
    if lies.get("marque"):
        blocs.append("<h3>%s</h3>\n<ul>\n%s\n</ul>" % (
            esc(t["h_marque"]), "\n".join(_li_essai(x, lang, base) for x in lies["marque"])))
    if lies.get("saison"):
        blocs.append("<h3>%s</h3>\n<ul>\n%s\n</ul>" % (
            esc(t["h_saison"]), "\n".join(_li_essai(x, lang, base) for x in lies["saison"])))
    return FICHE_CSS + """<main>
  <article class="wrap article fiche">
    <p class="crumbs"><a href="%s">%s</a> · <a href="%s">%s</a></p>
    <span class="eyebrow">%s · %s</span>
    <h1>%s</h1>
    <p class="lead">%s</p>
    <h2>%s</h2>
    %s
    <h2>%s</h2>
    <ul class="links">
      %s
    </ul>
    <h2>%s</h2>
    %s
    <p><a class="btn btn-line" href="%s">%s</a></p>
  </article>
</main>""" % (
        esc(accueil), esc("Home" if lang == "en" else "Accueil"),
        esc(index), esc(t["titre"]),
        esc(t["defi"]), esc(_cellule_valeur("saison", essai, t)),
        esc(titre_fiche(essai, lang)),
        esc(t["lead_fiche"].replace("%s", nom)),
        esc(t["h_mesures"]), tableau,
        esc(t["h_liens"]), "\n      ".join(liens_html),
        esc(t["h_autres"]), "\n    ".join(blocs),
        esc(index), esc(t["voir_tous"]),
    )
