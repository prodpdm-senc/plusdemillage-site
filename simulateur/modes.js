/* Simulateur Défi 500 km : modes Simple et Comparer, et sélecteur de mode.
   Même moteur (sim.js) et mêmes réglages de base que le mode Avancé (app.js, window.EVApp). Textes FR et EN ici. */
(function () {
  'use strict';
  const A = window.EVApp; if (!A) return;
  const { $, S, ROUTE, EN, LOC, label, byLabel, opts, esc, f0, f1, hm } = A;
  const L = (fr, en) => EN ? en : fr;
  const root = document.documentElement, KEY = 'evrm-mode-v1', MODES = ['simple', 'comparer', 'avance'];
  const MARGE_MIN = 6;   // écart moyen du simulateur sur le temps, 25 essais du Défi (voir SIM_CALIBRE dans build.py)
  const HOUR = 3600e3;

  // ---------- État commun à Simple et Comparer ----------
  const veh = [null, null];   // rien de choisi d'avance : les menus sont vides au chargement
  let cond = 'reel', toAdvanced = true;   // toAdvanced : le mode Avancé doit reprendre les choix d'ici

  // prochain départ à 9 h, comme la date proposée en mode Avancé
  const depart = () => { const d = new Date(); if (d.getHours() >= 9) d.setDate(d.getDate() + 1); d.setHours(9, 0, 0, 0); return d; };
  const TYPES = { hiver: { T: -10, rh: 75 }, ete: { T: 25, rh: 60 } };
  const CONDS = () => [['reel', new Date().getHours() < 9 ? L("Aujourd'hui", 'Today') : L('Demain', 'Tomorrow')],
    ['hiver', L('Hiver, −10 °C', 'Winter, −10 °C')], ['ete', L('Été, 25 °C', 'Summer, 25 °C')]];

  let wx = null;   // météo réelle partagée entre les simulations, gardée 1 h
  async function weather() {
    const t = TYPES[cond];
    if (t) return { manual: { T: t.T, rh: t.rh, p: 1013, ws: 0, wd: 270, precip: 0, snow: 0 } };
    const ms = depart().getTime();
    if (!wx || wx.ms !== ms || Date.now() - wx.at > HOUR) wx = { ms, at: Date.now(), W: await A.fetchWeather(ms) };
    return wx.W;
  }
  // mêmes réglages que ceux proposés au départ en mode Avancé
  function simulate(row, W) {
    const d = A.vehDefaults(row), dep = depart();
    const v = S.vehicleFromRncan(row, { ...d, winterTires: cond === 'reel' ? A.winterOn(dep) : cond === 'hiver' });
    return S.simulate(v, ROUTE, { departMs: dep.getTime(), socStart: 1, socMax: .9, reserveCharger: .1, reserveEnd: .1, minChargerKw: 50,
      teslaAccess: d.tesla, preferNetworks: true, precond: true, speedHwy: 110, wxAt: A.makeWxAt(W) });
  }
  const plugged = r => r.stops.reduce((a, s) => a + s.chargeMin, 0);
  const nStops = n => EN ? `${n} stop${n === 1 ? '' : 's'}` : `${n} arrêt${n > 1 ? 's' : ''}`;

  // ---------- Éléments partagés ----------
  const BOLT = '<svg class="bolt" viewBox="0 0 24 24" aria-hidden="true"><path d="M13.5 2 5 13.5h5.5L9.5 22 19 9.8h-6z"/></svg>';   // une recharge
  function picker(box, i, onChange) {
    box.className = 'pick';
    box.innerHTML = [L('Année', 'Year'), L('Marque', 'Make'), L('Modèle', 'Model')].map((t, k) => { const id = `${box.id}-${k}`; return `<div><label for="${id}">${t}</label><select id="${id}"></select></div>`; }).join('');
    const [y, mk, md] = box.querySelectorAll('select');
    const makes = () => { const m = [...new Set(A.rows.filter(r => r.year === +y.value).map(r => r.make))].sort(byLabel); opts(mk, m.map(x => [x, x]), '—'); };
    const models = () => { const m = A.rows.map((r, k) => [r, k]).filter(([r]) => r.year === +y.value && r.make === mk.value).sort((a, b) => byLabel(a[0].model, b[0].model));
      opts(md, m.map(([r, k]) => [k, r.model]), '—'); return m; };
    // garde la marque et le modèle quand ils existent aussi dans la nouvelle année
    y.onchange = () => { const m0 = mk.value, r0 = veh[i]; makes(); mk.value = m0; if (mk.selectedIndex < 0) mk.value = ''; const hit = models().find(([r]) => r0 && r.model === r0.model); if (hit) md.value = hit[1]; pick(); };
    mk.onchange = () => { models(); pick(); };
    md.onchange = pick;
    function pick() { veh[i] = md.value === '' ? null : A.rows[+md.value]; toAdvanced = toAdvanced || i === 0; onChange(); }
    return () => {   // remet les menus au véhicule courant
      opts(y, [...new Set(A.rows.map(r => r.year))].sort((a, b) => b - a).map(x => [x, x]), '—');
      const r = veh[i]; if (r) y.value = r.year; makes(); if (r) mk.value = r.make; models(); if (r) md.value = A.rows.indexOf(r);
    };
  }
  function conditions(box, onChange) {
    const draw = () => { box.innerHTML = CONDS().map(([k, t]) => `<button type="button" data-c="${k}" aria-pressed="${k === cond}">${t}</button>`).join(''); };
    box.onclick = e => { const b = e.target.closest('button'); if (!b) return; cond = b.dataset.c; toAdvanced = true; draw(); box.querySelector(`[data-c="${cond}"]`).focus(); onChange(); };
    return draw;
  }
  const basis = () => (cond === 'reel' ? L('Départ à 9 h, météo prévue sur le trajet', 'Departure at 9:00, forecast weather along the route')
    : cond === 'hiver' ? L("Pneus d'hiver, route sèche, sans vent", 'Winter tires, dry road, no wind') : L("Pneus d'été, route sèche, sans vent", 'Summer tires, dry road, no wind'))
    + L(' · 110 km/h, départ à 100 %, 10 % de réserve. Superchargeurs compris s\'ils aident (adaptateur requis pour certaines marques).', ' · 110 km/h, 100% at departure, 10% reserve. Superchargers included when they help (some makes need an adapter).');
  const trust = () => L(`Temps à environ ${MARGE_MIN} minutes près en moyenne, comparé à 25 essais réels. <a href="/methodologie/">Méthodologie</a>`,
    `Time within about ${MARGE_MIN} minutes on average, compared with 25 real tests. <a href="/en/methodology/">Methodology</a>`);
  // affiche le résultat le plus récent seulement, avec un état d'attente et d'erreur
  function runner(box, build) {
    let turn = 0;
    return async () => {
      const me = ++turn;
      if (box.innerHTML) box.classList.add('busy'); else box.innerHTML = `<div class="card">${L('Calcul en cours…', 'Calculating…')}</div>`;
      let html;
      try { html = await build(); }
      catch (e) { console.error(e); html = `<div class="card"><div class="err">${esc(e.message)}</div><p class="fine">${L('Choisis « Hiver » ou « Été » pour continuer sans prévisions.', 'Pick “Winter” or “Summer” to continue without a forecast.')}</p></div>`; }
      if (me === turn) { box.innerHTML = html; box.classList.remove('busy'); }
    };
  }
  const ask = t => `<div class="card">${t}</div>`;

  // ---------- Mode Simple ----------
  $('ms-simple').innerHTML = `<div class="card"><div id="s-pick"></div><div class="cond" id="s-cond"></div></div><div class="res" id="s-res"></div>
    <div class="go"><button type="button" id="s-cmp">${L('Comparer avec un autre', 'Compare with another')}</button><button type="button" id="s-adv">${L('Voir tous les détails', 'See all the details')}</button></div>`;
  const showSimple = runner($('s-res'), async () => {
    const row = veh[0]; $('ms-simple').querySelector('.go').hidden = !row;
    if (!row) return ask(L("Choisis l'année, la marque et le modèle pour voir le résultat.", 'Pick the year, make and model to see the result.'));
    const r = simulate(row, await weather()), total = r.totalKm, diff = Math.round((r.rangeHwy / r.rangeRncan - 1) * 100);
    const range = `<div><div class="l">${L('Autonomie à 110 km/h', 'Range at 110 km/h')}</div><div class="v">${f0(r.rangeHwy)}<small>km</small></div><div class="f">${L('Cote RNCan', 'NRCan rating')} : ${f0(r.rangeRncan)} km (${diff > 0 ? '+' : diff < 0 ? '−' : ''}${Math.abs(diff)} %)</div></div>`;
    if (!r.feasible) return `<div class="card"><p class="verdict">${L('Ce véhicule ne peut pas boucler le trajet avec ces réglages.', 'This vehicle cannot complete the route with these settings.')}</p><div class="big3">${range}</div><p class="fine">${basis()}</p></div>`;
    const turn = ROUTE.points.find(p => p.leg === 1).km / total * 100;
    return `<div class="card"><div class="big3">
        <div><div class="l">${L('Temps du Défi 500 km', '500 km Challenge time')}</div><div class="v">${hm(r.challengeH * 60)}</div><div class="f">${L('Recharge comprise', 'Charging included')}</div></div>
        ${range}
        <div><div class="l">${L('Recharge', 'Charging')}</div><div class="v">${r.stops.length ? `${f0(plugged(r))}<small>min</small>` : '0'}</div><div class="f">${r.stops.length ? nStops(r.stops.length) : L('Aucun arrêt', 'No stop')}</div></div>
      </div>
      <div class="track" aria-hidden="true"><i style="left:0"></i><i style="left:${turn}%"></i><i style="left:100%"></i>${r.stops.map(s => `<b style="left:${s.km / total * 100}%">${BOLT}</b>`).join('')}</div>
      <div class="ends"><span>LaSalle</span><span>Lévis</span><span>LaSalle</span></div>
      ${r.stops.length ? `<ol class="stops">${r.stops.map(s => `<li>${BOLT}<b>${esc(s.node.name)}</b> <span>${f0(s.chargeMin)} min, ${L('de', 'from')} ${f0(s.arrSoc * 100)} ${L('à', 'to')} ${f0(s.depSoc * 100)} %</span></li>`).join('')}</ol>` : ''}
      <p class="fine">${basis()}<br>${trust()}</p></div>`;
  });
  const drawPick = picker($('s-pick'), 0, () => showSimple()), drawCond = conditions($('s-cond'), () => showSimple());

  // ---------- Mode Comparer ----------
  $('ms-comparer').innerHTML = `<div class="card"><div class="duo"><div><h2>${L('Véhicule A', 'Vehicle A')}</h2><div id="c-a"></div></div><div><h2>${L('Véhicule B', 'Vehicle B')}</h2><div id="c-b"></div></div></div><div class="cond" id="c-cond"></div></div><div class="res" id="c-res"></div>`;
  const showCompare = runner($('c-res'), async () => {
    if (!veh[0] || !veh[1]) return ask(L('Choisis deux modèles pour les comparer.', 'Pick two models to compare them.'));
    const W = await weather(), r = veh.map(v => simulate(v, W)), ok = r.map(x => x.feasible);
    const name = i => `${veh[i].make} ${veh[i].model}` + (veh[0].make + veh[0].model === veh[1].make + veh[1].model ? ` ${veh[i].year}` : '');
    const min = r.map(x => Math.round(x.challengeH * 60)), gap = Math.abs(min[0] - min[1]);
    let verdict;
    if (veh[0] === veh[1]) verdict = L("C'est le même véhicule des deux côtés.", 'Both sides are the same vehicle.');
    else if (!ok[0] && !ok[1]) verdict = L('Aucun des deux ne peut boucler le trajet.', 'Neither can complete the route.');
    else if (!ok[0] || !ok[1]) verdict = L(`Seul ${esc(name(ok[0] ? 0 : 1))} peut boucler le trajet.`, `Only the ${esc(name(ok[0] ? 0 : 1))} can complete the route.`);
    else if (gap <= MARGE_MIN) verdict = L(`Presque égaux : ${gap} min d'écart, dans la marge du simulateur.`, `Nearly even: ${gap} min apart, within the simulator's margin.`);
    else verdict = L(`${esc(name(min[0] < min[1] ? 0 : 1))} finit ${gap} min plus tôt.`, `${esc(name(min[0] < min[1] ? 0 : 1))} finishes ${gap} min sooner.`);
    // en vert : le meilleur des deux, seulement si l'écart dépasse la marge
    const line = (t, vals, txt, better, margin) => { const d = vals[0] - vals[1], w = ok[0] && ok[1] && Math.abs(d) > margin ? (d * better > 0 ? 0 : 1) : -1;
      return `<div class="l">${t}</div>` + txt.map((x, i) => `<div class="v${i === w ? ' win' : ''}">${x}</div>`).join(''); };
    const rg = r.map(x => x.rangeHwy), ch = r.map(plugged), co = r.map(x => x.per100Trip);
    return `<div class="card"><p class="verdict">${verdict}</p><div class="vs">
      ${[0, 1].map(i => `<div class="h">${esc(label(veh[i]))}</div>`).join('')}
      ${line(L('Temps du Défi 500 km', '500 km Challenge time'), min, r.map((x, i) => ok[i] ? hm(min[i]) : L('Impossible', 'Not possible')), -1, MARGE_MIN)}
      ${line(L('Autonomie à 110 km/h', 'Range at 110 km/h'), rg, rg.map(x => `${f0(x)}<small>km</small>`), 1, .06 * Math.max(...rg))}
      ${line(L('Recharge', 'Charging'), ch, r.map((x, i) => ok[i] ? (x.stops.length ? `${f0(ch[i])}<small>min, ${nStops(x.stops.length)}</small>` : L('Aucune', 'None')) : '—'), -1, MARGE_MIN)}
      ${line(L('Consommation', 'Consumption'), co, co.map(x => `${f1(x)}<small>kWh/100 km</small>`), -1, .06 * Math.max(...co))}
      </div><p class="fine">${L('En vert : un avantage plus grand que la marge du simulateur.', "In green: an advantage larger than the simulator's margin.")} ${basis()}<br>${trust()}</p></div>`;
  });
  const drawA = picker($('c-a'), 0, () => showCompare()), drawB = picker($('c-b'), 1, () => showCompare()), drawCond2 = conditions($('c-cond'), () => showCompare());

  // ---------- Mode Avancé : reprend le véhicule et les conditions choisis en Simple ou Comparer ----------
  function openAdvanced() {
    if (!toAdvanced) { window.dispatchEvent(new Event('resize')); return; }
    toAdvanced = false;
    if (A.chosen) { $('clearModel').click(); $('selYear').blur(); }   // repart des réglages de base du véhicule
    if (veh[0]) A.setRow(veh[0]);
    const d = depart(), t = TYPES[cond], p2 = n => String(n).padStart(2, '0');
    $('date').value = `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())}`; $('time').value = '09:00';
    $('winter').checked = t ? cond === 'hiver' : A.winterOn(d);
    if (t) { $('mT').value = t.T; $('mRh').value = t.rh; $('mP').value = 1013; $('mWs').value = 0; $('mPr').value = 'dry'; }
    A.setWxMode(t ? 'manual' : 'auto');
    if (veh[0]) { A.run(); A.setView('out'); } else A.setView('in');
  }

  // ---------- Sélecteur de mode ----------
  function setMode(m, save) {
    const from = root.dataset.mode; root.dataset.mode = m;
    document.querySelectorAll('.modes button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.mode === m)));
    if (save) {
      try { localStorage.setItem(KEY, m); } catch (e) { /* le mode vaut pour cette visite */ }
      history.replaceState(null, '', location.pathname + location.search + '#' + m);   // chemin complet : la page anglaise a un <base>
      if (from === 'avance' && m !== 'avance' && A.chosen && A.chosen !== veh[0]) veh[0] = A.chosen;
    }
    if (m === 'simple') { drawPick(); drawCond(); showSimple(); }
    else if (m === 'comparer') { drawA(); drawB(); drawCond2(); showCompare(); }
    else openAdvanced();
  }
  const go = m => { setMode(m, true); window.scrollTo({ top: 0, behavior: 'instant' }); };
  document.querySelector('.modes').onclick = e => { const b = e.target.closest('button'); if (b) setMode(b.dataset.mode, true); };
  $('s-cmp').onclick = () => go('comparer');
  $('s-adv').onclick = () => go('avance');
  window.addEventListener('hashchange', () => { const m = location.hash.slice(1); if (MODES.includes(m) && m !== root.dataset.mode) setMode(m, true); });
  setMode(MODES.includes(root.dataset.mode) ? root.dataset.mode : 'simple', false);
})();
