"""Page « Résultats du Défi 500 km » : tableau en lecture seule alimenté par le Google Sheet d'Alex.

Au moment de la construction, on lit le fichier (public, lecture seule; les lignes masquées par Alex, résultats d'anciens trajets, sont ignorées) et on en fait un tableau HTML
complet : la page fonctionne sans JavaScript. Dans le navigateur, un petit script ajoute le tri, les
filtres et va relire le fichier en direct, pour que les nouveaux résultats apparaissent sans reconstruction.
Si Google est injoignable à la construction, on retombe sur data/resultats.json (dernière copie réussie).
"""
import csv
import io
import json
import re
import urllib.request
from html import escape as esc
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SHEET_ID = "1vO2s7QtLIV5pxcJDFrbUe3bgFumtiEtT"
URL_CSV = "https://docs.google.com/spreadsheets/d/%s/gviz/tq?tqx=out:csv" % SHEET_ID
URL_VUE = "https://docs.google.com/spreadsheets/d/%s/edit" % SHEET_ID
COPIE = ROOT / "data" / "resultats.json"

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

TEXTES = {
    "fr": {
        "titre": "Résultats du Défi 500 km",
        "desc": "Tous les véhicules testés au Défi 500 km de Plus de Millage : temps total, recharges, consommation et conditions de chaque essai.",
        "lead": "Chaque véhicule testé au Défi 500 km, avec les mesures prises par Alex sur la route. Le tableau se met à jour à partir de notre fichier de résultats.",
        "tous": "Tous", "ete": "Été", "hiver": "Hiver", "cherche": "Chercher un véhicule…",
        "compte": "%d véhicules", "aucun": "Aucun véhicule ne correspond.",
        "vehicule": "Véhicule", "saison": "Saison pneus", "temps_total": "Temps total", "recharges": "Recharges",
        "temps_recharge": "Temps de recharge", "conso": "Conso (kWh/100 km)", "temp": "Temp. (°C)",
        "vmoy": "Vitesse moy. (km/h)", "vmoy_recharge": "Vitesse moy. avec recharge (km/h)",
        "batterie": "Batterie (kWh)", "pmax": "Pmax recharge (kW)", "trajet": "Trajet", "note": "Note",
        "notes_titre": "Pour bien lire le tableau",
        "notes": ["Le temps total comprend la conduite et les recharges.",
                  "La température, la saison et le trajet varient d’un essai à l’autre : comparez avec prudence.",
                  "S/O : non applicable (aucune recharge nécessaire)."],
        "source": "Ouvrir le fichier source", "retour": "← Tous nos outils", "mis_a_jour": "Données en lecture seule.",
        "methode": "Méthodologie du Défi 500 km", "methode_href": "/methodologie/",
        "so": "S/O", "defi": "Défi 500 km", "classement": "Classé par temps total, du plus rapide au plus lent.",
        "ete_val": "Été", "hiver_val": "Hiver",
    },
    "en": {
        "titre": "500 km Challenge results",
        "desc": "Every vehicle tested in the Plus de Millage 500 km Challenge: total time, charging stops, consumption and the conditions of each run.",
        "lead": "Every vehicle tested in the 500 km Challenge, with the readings Alex took on the road. The table updates from our results file.",
        "tous": "All", "ete": "Summer", "hiver": "Winter", "cherche": "Search a vehicle…",
        "compte": "%d vehicles", "aucun": "No vehicle matches.",
        "vehicule": "Vehicle", "saison": "Tire season", "temps_total": "Total time", "recharges": "Charging stops",
        "temps_recharge": "Charging time", "conso": "Consumption (kWh/100 km)", "temp": "Temp. (°C)",
        "vmoy": "Avg. speed (km/h)", "vmoy_recharge": "Avg. speed incl. charging (km/h)",
        "batterie": "Battery (kWh)", "pmax": "Peak charge (kW)", "trajet": "Route", "note": "Note",
        "notes_titre": "How to read the table",
        "notes": ["Total time includes driving and charging.",
                  "Temperature, season and route differ from one run to the next: compare with care.",
                  "N/A: not applicable (no charging stop needed)."],
        "source": "Open the source file", "retour": "← All our tools", "mis_a_jour": "Read-only data.",
        "methode": "500 km Challenge methodology", "methode_href": "/en/methodology/",
        "so": "N/A", "defi": "500 km Challenge", "classement": "Ranked by total time, fastest to slowest.",
        "ete_val": "Summer", "hiver_val": "Winter",
    },
}


def _telecharger():
    req = urllib.request.Request(URL_CSV, headers={"User-Agent": "Mozilla/5.0 (build plusdemillage.com)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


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


def lire_lignes(texte_csv):
    rows = list(csv.reader(io.StringIO(texte_csv)))
    # première ligne contenant « Constructeur » = entêtes
    i = next(k for k, r in enumerate(rows) if any(c.strip() == "Constructeur" for c in r))
    idx = {ENTETES_SOURCE[c.strip()]: j for j, c in enumerate(rows[i]) if c.strip() in ENTETES_SOURCE}
    manquantes = set(COLONNES) - set(idx)
    if manquantes:
        raise ValueError("colonnes introuvables dans le fichier : %s" % sorted(manquantes))
    sortie = []
    for r in rows[i + 1:]:
        d = {k: (r[j].strip() if j < len(r) else "") for k, j in idx.items()}
        if not d["modele"]:
            continue
        d["temps_total"] = _heure(d["temps_total"])
        d["temps_recharge"] = _heure(d["temps_recharge"])
        d["minutes"] = _minutes(d["temps_total"])
        sortie.append(d)
    sortie.sort(key=lambda d: (d["minutes"] is None, d["minutes"] or 0))
    return sortie


def charger_resultats():
    try:
        lignes = lire_lignes(_telecharger())
        if len(lignes) < 5:
            raise ValueError("fichier suspect : %d lignes" % len(lignes))
        COPIE.parent.mkdir(exist_ok=True)
        COPIE.write_text(json.dumps(lignes, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return lignes
    except Exception as e:  # noqa: BLE001 - on veut toujours construire le site
        print("AVERTISSEMENT : Google Sheet injoignable ou illisible (%s) ; copie locale utilisée" % e)
        return json.loads(COPIE.read_text(encoding="utf-8")) if COPIE.exists() else []


def _cellule_valeur(cle, d, t):
    v = d.get(cle, "")
    if cle in ("pmax", "temps_recharge") and v.upper() in ("S/O", ""):
        return t["so"]
    if cle == "temps_recharge" and v == "0h00":
        return t["so"]
    if cle == "saison":
        return t["hiver_val"] if v.lower().startswith("h") else t["ete_val"]
    return v


def _ligne_html(rang, d, t):
    saison = "hiver" if d["saison"].lower().startswith("h") else "ete"
    nom = '<span class="mk">%s</span><b>%s</b>' % (esc(d["constructeur"]), esc(d["modele"]))
    cellules = ['<td class="rk">%d</td>' % rang, '<th scope="row" class="veh">%s</th>' % nom,
                '<td><span class="pill %s">%s</span></td>' % (saison, esc(_cellule_valeur("saison", d, t)))]
    for cle in ("temps_total", "recharges", "temps_recharge", "conso", "temp", "vmoy", "vmoy_recharge", "batterie", "pmax"):
        cellules.append('<td class="num%s">%s</td>' % (" tt" if cle == "temps_total" else "", esc(_cellule_valeur(cle, d, t))))
    cellules.append('<td class="txt">%s</td>' % esc(d["trajet"]))
    cellules.append('<td class="txt note">%s</td>' % esc(d["note"]))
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
  var data = CFG.rows, season = "all", sortKey = "minutes", sortDir = 1;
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
  function row(i,d){
    var s = isW(d) ? "hiver" : "ete";
    var h = '<tr data-s="'+s+'"><td class="rk">'+(i+1)+'</td>'
      + '<th scope="row" class="veh"><span class="mk">'+esc(d.constructeur)+'</span><b>'+esc(d.modele)+'</b></th>'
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
  }
  document.querySelectorAll(".res .seg button").forEach(function(b){
    b.addEventListener("click", function(){
      season = b.dataset.s;
      document.querySelectorAll(".res .seg button").forEach(function(x){x.setAttribute("aria-pressed", x===b)});
      render();
    });
  });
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
  /* --- lecture en direct du fichier : les nouveaux résultats s'affichent sans reconstruction --- */
  function csv(t){
    var rows=[],r=[],c="",q=false,i=0;
    for(;i<t.length;i++){var ch=t[i];
      if(q){ if(ch==='"'){ if(t[i+1]==='"'){c+='"';i++} else q=false } else c+=ch }
      else if(ch==='"') q=true; else if(ch===","){r.push(c);c=""}
      else if(ch==="\n"){r.push(c);rows.push(r);r=[];c=""} else if(ch!=="\r") c+=ch;
    }
    if(c||r.length){r.push(c);rows.push(r)} return rows;
  }
  function heure(t){t=(t||"").trim(); if(t==="0")return "0h00"; var m=/^(\d+)h(\d+)$/.exec(t); return m?m[1]+"h"+("0"+m[2]).slice(-2):t}
  function mins(t){var m=/^(\d+)h(\d+)$/.exec(t||"");return m?(+m[1])*60+(+m[2]):null}
  fetch(CFG.url, {cache:"no-store"}).then(function(r){ if(!r.ok) throw 0; return r.text(); }).then(function(t){
    var rows = csv(t), h = -1, i;
    for(i=0;i<rows.length;i++){ if(rows[i].some(function(c){return c.trim()==="Constructeur"})){h=i;break} }
    if(h<0) return;
    var idx = {}; rows[h].forEach(function(c,j){ var k = CFG.heads[c.trim()]; if(k) idx[k]=j; });
    if(Object.keys(idx).length < CFG.cols) return;
    var out = [];
    rows.slice(h+1).forEach(function(r){
      var d = {}; Object.keys(idx).forEach(function(k){ d[k] = (r[idx[k]]||"").trim(); });
      if(!d.modele) return;
      d.temps_total = heure(d.temps_total); d.temps_recharge = heure(d.temps_recharge); d.minutes = mins(d.temps_total);
      out.push(d);
    });
    if(out.length >= 5){ data = out; render(); }
  }).catch(function(){ /* on garde la copie intégrée à la page */ });
  render();
})();
</script>
"""


def contenu_page(lang, lignes):
    t = TEXTES[lang]
    th = lambda cle, libelle, cls="", direction="": '<th scope="col" class="%s" data-k="%s"%s>%s</th>' % (
        cls, cle, (' data-dir="%s"' % direction) if direction else "", esc(libelle))
    entetes = ('<th scope="col" class="l" data-k="rk" style="text-align:center">#</th>'
               + th("modele", t["vehicule"], "l")
               + th("saison", t["saison"], "l")
               + "".join(th(c, t[c], "", "1" if c in ("temps_total", "recharges", "temps_recharge", "conso") else "-1")
                         for c in ("temps_total", "recharges", "temps_recharge", "conso", "temp", "vmoy", "vmoy_recharge", "batterie", "pmax"))
               + th("trajet", t["trajet"], "l") + th("note", t["note"], "l"))
    corps = "\n".join(_ligne_html(i + 1, d, t) for i, d in enumerate(lignes))
    cfg = {"url": URL_CSV, "t": {k: t[k] for k in ("tous", "ete", "hiver", "compte", "so")},
           "rows": lignes, "heads": ENTETES_SOURCE, "cols": len(COLONNES)}
    cfg_json = json.dumps(cfg, ensure_ascii=False).replace("</", "<\\/")
    accueil = "/en/" if lang == "en" else "/"
    notes = "".join("<li>%s</li>" % esc(n) for n in t["notes"])
    return CSS + """<main>
  <section class="res">
    <div class="wrap">
      <a class="back" href="%(accueil)s#outils">%(retour)s</a>
      <a class="back" href="%(methode_href)s">%(methode)s</a>
      <span class="eyebrow">%(defi)s</span>
      <h1>%(titre)s</h1>
      <p class="lead">%(lead)s</p>
      <div class="bar">
        <div class="seg" role="group" aria-label="%(saison)s">
          <button type="button" data-s="all" aria-pressed="true">%(tous)s</button>
          <button type="button" data-s="ete" aria-pressed="false">%(ete)s</button>
          <button type="button" data-s="hiver" aria-pressed="false">%(hiver)s</button>
        </div>
        <input class="search" type="search" placeholder="%(cherche)s" aria-label="%(cherche)s">
        <span class="count" aria-live="polite">%(compte)s</span>
      </div>
      <p class="hint">%(classement)s</p>
      <div class="scroll" tabindex="0">
        <table>
          <thead><tr>%(entetes)s</tr></thead>
          <tbody>
%(corps)s
          </tbody>
        </table>
        <p class="vide" hidden>%(aucun)s</p>
      </div>
      <div class="notes">
        <h2>%(notes_titre)s</h2>
        <ul>%(notes)s</ul>
      </div>
      <p class="src"><a class="btn btn-line" href="%(url_vue)s" rel="noopener">%(source)s ↗</a></p>
    </div>
  </section>
</main>
<script type="application/json" id="res-cfg">%(cfg)s</script>
%(js)s""" % {
        "accueil": accueil, "retour": esc(t["retour"]), "methode": esc(t["methode"]), "methode_href": esc(t["methode_href"]),
        "defi": esc(t["defi"]), "titre": esc(t["titre"]), "lead": esc(t["lead"]),
        "saison": esc(t["saison"]), "tous": esc(t["tous"]), "ete": esc(t["ete"]), "hiver": esc(t["hiver"]),
        "cherche": esc(t["cherche"]), "compte": esc(t["compte"] % len(lignes)), "classement": esc(t["classement"]),
        "entetes": entetes, "corps": corps, "aucun": esc(t["aucun"]), "notes_titre": esc(t["notes_titre"]),
        "notes": notes, "url_vue": URL_VUE, "source": esc(t["source"]), "cfg": cfg_json, "js": JS}
