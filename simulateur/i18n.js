/* Simulateur Défi 500 km : version anglaise.
   La page française reste la référence. Sur la page /en/ (html lang="en"), ce module traduit
   le texte affiché (statique et généré par app.js) avec les tables ci-dessous. */
(function () {
  'use strict';
  const EN = /^en/i.test(document.documentElement.lang || '');
  window.EVI18N = { en: EN, loc: EN ? 'en-CA' : 'fr-CA' };
  if (!EN) return;

  // Textes exacts (texte du nœud sans les espaces de début et de fin)
  const EXACT = {
    // En-tête
    'Simulateur Défi 500 km': '500 km Challenge Simulator',
    'Défi 500 km': '500 km Challenge',
    // Modes (le reste des textes des modes est dans modes.js)
    'Comparer': 'Compare', 'Avancé': 'Advanced', "Mode d'affichage": 'Display mode',
    "2600 rue Léger (LaSalle) → A-20 Est sortie 314 (Lévis) → retour · 110 km/h sur l'autoroute": '2600 Léger Street (LaSalle) → Hwy 20 East, exit 314 (Lévis) → return · 110 km/h on the highway',
    'Ordre des cartes par défaut': 'Default card order',
    "Remettre les cartes dans leur ordre d'origine": 'Put the cards back in their original order',
    'Itinéraire': 'Route',
    "Simulateur d'autonomie pour le trajet du Défi 500 km de": 'Range simulator for the 500 km Challenge route by',
    '(509 km). Véhicules et cotes RNCan, météo Open-Meteo et bornes rapides.': '(509 km). Vehicles and NRCan ratings, Open-Meteo weather and fast chargers.',
    'Tableau Défi 500 km': '500 km Challenge results',
    // Cartes
    '· Véhicule': '· Vehicle', '· Trajet': '· Trip', '· Météo': '· Weather',
    '▶ Simuler le trajet': '▶ Run simulation', 'Simulation…': 'Simulating…',
    'Année': 'Year', 'Marque': 'Make', 'Modèle (version RNCan)': 'Model (NRCan trim)',
    'Effacer': 'Clear', 'Effacer le véhicule': 'Clear vehicle',
    'Autonomie RNCan (km)': 'NRCan range (km)', 'ex. 463': 'e.g. 463',
    'Batterie utilisable (kWh)': 'Usable battery (kWh)', 'Recharge DC max (kW)': 'Max DC charging (kW)',
    'Thermopompe': 'Heat pump', 'Architecture 800 V': '800 V architecture', "Pneus d'hiver": 'Winter tires',
    'Paramètres avancés (masse, aérodynamisme, coefficients EPA)': 'Advanced settings (mass, aerodynamics, EPA coefficients)',
    'Masse avec occupants (kg)': 'Mass with occupants (kg)',
    'Valeurs typiques de la catégorie RNCan. Le modèle est recalé sur la cote autoroute RNCan, donc un CdA approximatif change surtout la sensibilité au vent et à la vitesse.':
      'Typical values for the NRCan category. The model is calibrated to the NRCan highway rating, so an approximate CdA mainly changes sensitivity to wind and speed.',
    "Aéro et pertes de roulement tirées des coefficients A/B/C de l'EPA (CdA équivalent affiché à titre indicatif). La masse sert aux pentes.":
      'Aero and rolling losses come from the EPA A/B/C coefficients (equivalent CdA shown for reference). Mass is used for grades.',
    'Date de départ': 'Departure date', 'Heure': 'Time', 'Autoroute (km/h)': 'Highway (km/h)',
    'Départ (%)': 'Start (%)', 'Charge max (%)': 'Max charge (%)', 'Réserve borne (%)': 'Charger reserve (%)',
    'Réserve arrivée (%)': 'Arrival reserve (%)', 'Bornes ≥ (kW)': 'Chargers ≥ (kW)',
    'Accès aux Superchargeurs Tesla': 'Tesla Supercharger access',
    'Prioriser Circuit électrique, Sprint, Tesla et Couche-Tard': 'Prioritize Circuit électrique, Sprint, Tesla and Couche-Tard',
    "Les autres réseaux ne sont choisis que s'ils font gagner plus de 15 min.": 'Other networks are only chosen if they save more than 15 min.',
    'Préchauffage de la batterie avant recharge': 'Battery preconditioning before charging',
    'Prévisions / historique': 'Forecast / history', 'Manuelle': 'Manual',
    "Open-Meteo (modèles GEM d'Environnement Canada, GFS, ECMWF) : température, vent à 10 m, pression, humidité et précipitations à l'heure de passage, en 10 points du trajet. Jusqu'à 16 jours à l'avance, ou une date passée.":
      'Open-Meteo (Environment Canada GEM, GFS and ECMWF models): temperature, wind at 10 m, pressure, humidity and precipitation at the time of passage, at 10 points along the route. Up to 16 days ahead, or a past date.',
    'Température (°C)': 'Temperature (°C)', 'Pression (hPa)': 'Pressure (hPa)', 'Vent (km/h)': 'Wind (km/h)', 'Vent venant du': 'Wind from',
    'Nord': 'North', 'Nord-Est': 'North-East', 'Est': 'East', 'Sud-Est': 'South-East', 'Sud': 'South', 'Sud-Ouest': 'South-West', 'Ouest': 'West', 'Nord-Ouest': 'North-West',
    'Humidité (%)': 'Humidity (%)', 'Chaussée': 'Road', 'Sèche': 'Dry', 'Mouillée (pluie)': 'Wet (rain)', 'Enneigée / gadoue': 'Snowy / slush',
    'Entre un véhicule et son autonomie RNCan, puis lance la simulation.': 'Enter a vehicle and its NRCan range, then run the simulation.',
    // Sources
    'Cotes RNCan :': 'NRCan ratings:', 'charger un CSV plus récent': 'load a newer CSV',
    'Itinéraire : OSRM / OpenStreetMap (': 'Route: OSRM / OpenStreetMap (', 'km), altitudes Open-Meteo': 'km), Open-Meteo elevations',
    'Bornes rapides : base officielle RNCan/AFDC (puissance par connecteur), OpenStreetMap et ajouts vérifiés (Recharge Sprint) :':
      'Fast chargers: official NRCan/AFDC database (power per connector), OpenStreetMap and verified additions (Recharge Sprint):',
    'sites à moins de 2,5 km du trajet': 'sites within 2.5 km of the route',
    "Résistance à l'avancement : coefficients Road Load (A/B/C) des « Test Car List » de l'EPA, 2012-2026": 'Rolling resistance: Road Load coefficients (A/B/C) from the EPA “Test Car Lists”, 2012-2026',
    'Validation : tableau Défi 500 km de PDM (25 essais : écart moyen de conso +1,1 %, écart absolu moyen 5,8 %)':
      'Validation: PDM 500 km Challenge table (25 tests: average consumption deviation +1.1%, mean absolute deviation 5.8%)',
    // Onglets téléphone et contrôles des cartes
    'Affichage sur téléphone': 'Phone view', 'Réglages': 'Settings', 'véhicule, trajet, météo': 'vehicle, trip, weather', 'Résultats': 'Results',
    'Monter': 'Move up', 'Monter la carte': 'Move card up', 'Descendre': 'Move down', 'Descendre la carte': 'Move card down', 'Glisser pour déplacer': 'Drag to move',
    // Sélecteurs
    'Année…': 'Year…', 'Marque…': 'Make…',
    // Validation du véhicule
    '✗ Introuvable dans le CSV RNCan.': '✗ Not found in the NRCan CSV.',
    "Vérifie l'année et le nom du modèle (choisis dans la liste).": 'Check the year and model name (pick from the list).',
    'Pas de coefficients Road Load EPA pour ce modèle : valeurs typiques de la catégorie.': 'No EPA Road Load coefficients for this model: typical values for the category.',
    'Autres variantes': 'Other variants', '✓ Validé RNCan': '✓ Validated by NRCan', '✗ Ne concorde pas.': "✗ Doesn't match.",
    // Météo et erreurs
    'Les 10 prochains jours': 'Next 10 days', 'Calcul des prévisions…': 'Computing forecasts…',
    'Aucune prévision disponible pour les prochains jours.': 'No forecast available for the coming days.',
    'Jour': 'Day', 'Vent': 'Wind', 'Conso': 'Consumption', 'Recharges': 'Charges', 'Temps total': 'Total time',
    'meilleur': 'best', 'impossible': 'not possible', 'Choisir': 'Pick',
    "Choisis d'abord un véhicule présent dans le CSV RNCan.": 'First pick a vehicle that is in the NRCan CSV.',
    'Date ou heure invalide.': 'Invalid date or time.',
    "Open-Meteo ne prévoit que 16 jours à l'avance. Choisis une date plus proche ou passe en météo manuelle.": 'Open-Meteo only forecasts 16 days ahead. Pick a closer date or switch to manual weather.',
    'Météo manuelle': 'Manual weather', 'Aucun instantané météo.': 'No weather snapshot.',
    'Colonnes RNCan non reconnues (fichier « Battery Electric Vehicles » attendu).': 'NRCan columns not recognized (a “Battery Electric Vehicles” file is expected).',
    // Résultats
    'Résumé': 'Summary', 'Hiver': 'Winter', 'Été': 'Summer',
    'Temps du Défi (500 km)': 'Challenge time (500 km)', 'Temps du Défi': 'Challenge time', 'Arrêts de recharge': 'Charging stops', 'arrêts': 'stops', 'arrêt': 'stop',
    'Consommation moyenne': 'Average consumption', 'trajet impossible': 'trip not possible',
    'Trajet impossible avec ces réglages.': 'Trip not possible with these settings.',
    "Aucune combinaison de bornes ne permet de boucler le trajet en gardant les réserves demandées. Essaie d'abaisser la puissance minimale des bornes, d'activer les Superchargeurs ou de réduire les réserves.":
      'No combination of chargers can complete the trip while keeping the requested reserves. Try lowering the minimum charger power, enabling Superchargers or reducing the reserves.',
    'Aller et retour': 'Outbound and return', 'Retour : Lévis → LaSalle': 'Return: Lévis → LaSalle', 'Aller : LaSalle → Lévis': 'Outbound: LaSalle → Lévis',
    'État de charge le long du trajet': 'State of charge along the trip', 'État de charge': 'State of charge', 'Altitude': 'Elevation',
    'Recharge': 'Charging', 'Bornes utilisables': 'Usable chargers', 'État de charge selon la distance': 'State of charge by distance',
    'Sortie 314 · demi-tour': 'Exit 314 · turnaround',
    'Borne': 'Charger', 'Puissance': 'Power', 'Arrivée': 'Arrival', 'Départ': 'Departure', 'Énergie': 'Energy', 'Branché': 'Plugged in',
    'hors réseaux prioritaires': 'outside priority networks', 'supposé': 'assumed', 'Superchargeur': 'Supercharger',
    'Aucun plan de recharge possible.': 'No charging plan possible.',
    "Où va l'énergie": 'Where the energy goes', 'Aérodynamisme': 'Aerodynamics', 'Roulement': 'Rolling resistance', 'Pentes (net)': 'Grades (net)',
    'Chauffage / clim': 'Heating / A/C', 'Accessoires': 'Accessories', 'Batterie froide + préchauffage': 'Cold battery + preconditioning',
    'Ligne pour le tableau Défi 500 km': 'Row for the 500 km Challenge table', 'Véhicule': 'Vehicle', 'Saison pneus': 'Tire season',
    'Capacité (kWh)': 'Capacity (kWh)', '# recharges': '# charges', 'Temps recharge': 'Charging time', 'Vitesse moy.': 'Avg speed',
    'Vmoy. + recharge': 'Avg speed + charging', 'Conso (kWh/100 km)': 'Consumption (kWh/100 km)', 'Temp. ext': 'Outside temp.',
    'A20 MTL-QC (simulé)': 'A20 MTL-QC (simulated)', 'Copier pour Excel': 'Copy for Excel', 'Copié ✓': 'Copied ✓',
    'Lieu': 'Place', 'Sens': 'Direction', 'Effet': 'Effect', 'Pression': 'Pressure', 'Humidité': 'Humidity', 'Précip.': 'Precip.',
    'Retour': 'Return', 'Aller': 'Outbound',
    "Vent mesuré à 10 m, ramené à environ 65 % à hauteur d'auto. « De face » = vitesse d'air ajoutée (+) ou retranchée (−) à la vitesse de l'auto.":
      'Wind measured at 10 m, scaled to about 65% at car height. “Headwind” = air speed added (+) or subtracted (−) from the car’s speed.',
    'Carte': 'Map', 'Hypothèses du modèle': 'Model assumptions',
    "Pas de coefficients EPA pour ce modèle : masse et CdA typiques de la catégorie RNCan.": 'No EPA coefficients for this model: typical mass and CdA for the NRCan category.',
    "Froid : réchauffage de l'habitacle et de la batterie au départ, préchauffage avant chaque recharge rapide, capacité utilisable réduite sous 10 °C.":
      'Cold: cabin and battery warm-up at departure, preconditioning before each fast charge, usable capacity reduced below 10 °C.',
    // Trajet sans arrêt
    'Trajet sans arrêt': 'Trip without stopping', 'Appliquer': 'Apply', 'Partir à 100 %': 'Start at 100%', 'insuffisant seul': 'not enough alone',
    'Arriver avec moins de réserve': 'Arrive with less reserve',
    "Le temps de route s'allonge, mais sans arrêt.": 'Driving time gets longer, but with no stop.',
    "Sous 90 km/h, reste dans la voie de droite (minimum légal 60 km/h sur l'autoroute).": 'Below 90 km/h, stay in the right lane (legal minimum 60 km/h on the highway).',
    // Carte
    'Carte du trajet et des bornes': 'Map of the route and chargers', '2600 rue Léger, LaSalle': '2600 Léger Street, LaSalle',
    'A-20 sortie 314, demi-tour': 'Hwy 20 exit 314, turnaround', 'Départ : LaSalle': 'Start: LaSalle', 'Sortie 314 (Lévis)': 'Exit 314 (Lévis)',
    "© contributeurs d'OpenStreetMap": '© OpenStreetMap contributors', 'Départ / arrivée': 'Start / finish', 'Sortie 314': 'Exit 314',
    'A-20 sortie 314 (Lévis) · demi-tour': 'Hwy 20 exit 314 (Lévis) · turnaround', 'Lévis (sortie 314)': 'Lévis (exit 314)',
  };

  const nbsp = ' ';
  // Textes qui contiennent des nombres ou des morceaux variables (appliqués dans l'ordre)
  const RX = [
    [/Modèle \((\d+)\)…/g, 'Model ($1)…'],
    [/^· départ à (\d+) h (\d+)$/, '· departure at $1:$2'],
    [/Les 10 prochains jours · départ à (\d+) h (\d+)/, 'Next 10 days · departure at $1:$2'],
    [/Calcul des prévisions… jour (\d+) sur 10/, 'Computing forecasts… day $1 of 10'],
    [/^(-?[\d\s.,−]+) à (-?[\d\s.,−]+)( °C)?$/, '$1 to $2$3'],
    [/outil RNCan (\d{4})/, 'NRCan tool $1'], [/ VÉ, /, ' EVs, '],
    [/Autonomie (\d+) km\/h/, 'Range at $1 km/h'],
    [/^Autonomie à (\d+) km\/h \(100 → 0 %\)$/, 'Range at $1 km/h (100 → 0%)'],
    [/^RNCan indique$/, 'NRCan lists'],
    [/^RNCan /, 'NRCan '],
    [/ · 100 → 10 % : /, ' · 100 → 10%: '],
    [/^Départ (\S+) · retour (\S+) · /, 'Departure $1 · back $2 · '],
    [/ min branché · (\d+) min d'arrêt au total/, ' min plugged in · $1 min stopped in total'],
    [/ · arrivée à /, ' · arrival at '],
    [/^(\d+(?:[.,]\d+)?) pts$/, '$1 pts'],
    [/ °C en moyenne · vent de face /, ' °C on average · headwind '],
    [/ °C en moyenne · vent arrière /, ' °C on average · tailwind '],
    [/\(moyenne, à hauteur d'auto\)/, '(average, at car height)'],
    [/^de face /, 'headwind '], [/^arrière /, 'tailwind '],
    [/ cm neige$/, ' cm snow'],
    [/ · détour /, ' · detour '], [/ · Superchargeur/, ' · Supercharger'],
    [/borne (\S+) kW, limitée en (\d+) V/, 'charger $1 kW, limited at $2 V'],
    [/Arrêts choisis pour minimiser le temps total \(recharge \+ (\d+) min de manœuvre par arrêt \+ détour\)\. La simulation recharge juste assez pour finir avec (\S+) % de réserve\./,
      'Stops chosen to minimize total time (charging + $1 min of maneuvering per stop + detour). The simulation charges just enough to finish with a $2% reserve.'],
    [/^Aucune recharge nécessaire : arrivée à (\S+) %\.$/, 'No charging needed: arrival at $1%.'],
    [/Densité de l'air moyenne (\S+) kg\/m³ · batterie utilisable (\S+) kWh à (\S+) °C \((\S+) kWh à 10 °C et plus\)/,
      'Average air density $1 kg/m³ · usable battery $2 kWh at $3 °C ($4 kWh at 10 °C and above)'],
    [/^Météo à l'heure de passage · /, 'Weather at passage time · '],
    // Validation du véhicule
    [/^trouvé\. Entre l'autonomie RNCan pour valider \(RNCan : (\S+) km\)\.$/, 'found. Enter the NRCan range to validate (NRCan: $1 km).'],
    [/^Utiliser (\S+) km$/, 'Use $1 km'], [/^Corriger à (\S+) km$/, 'Correct to $1 km'],
    [/^pour (.*) \(tu as entré (\S+) km\)\.$/, 'for $1 (you entered $2 km).'],
    [/ \(correspondance approximative : vérifie la variante\)/, ' (approximate match: check the variant)'],
    [/ kg d'essai/, ' kg test weight'],
    [/ · source : outil de recherche RNCan \(CSV 2027 pas encore publié\)/, ' · source: NRCan search tool (2027 CSV not yet published)'],
    [/ · ville (\S+) \/ autoroute (\S+) \/ combinée (\S+) kWh\/100 km · autonomie (\S+) km/, ' · city $1 / highway $2 / combined $3 kWh/100 km · range $4 km'],
    [/Batterie estimée d'après RNCan \(autonomie × conso combinée × 90 %\)\. Puissance DC : /, 'Battery estimated from NRCan (range × combined consumption × 90%). DC power: '],
    [/\. Ajuste au besoin\./, '. Adjust as needed.'],
    [/Défi (500|250) km PDM/g, '$1 km Challenge (PDM)'], [/estimation \(à vérifier\)/, 'estimate (to be verified)'],
    // Météo
    [/Météo manuelle/, 'Manual weather'],
    [/Open-Meteo \(prévisions\/analyses\)/, 'Open-Meteo (forecasts/analyses)'], [/Open-Meteo \(prévisions\)/, 'Open-Meteo (forecasts)'],
    [/Open-Meteo \(archives ERA5\)/, 'Open-Meteo (ERA5 archive)'], [/Open-Meteo, instantané du /, 'Open-Meteo, snapshot from '],
    [/ — copie du (.*) \(service momentanément surchargé\)/, ' — copy from $1 (service temporarily overloaded)'],
    [/^Prévisions indisponibles : /, 'Forecasts unavailable: '],
    [/^Météo indisponible : (.*)\. Réessaie dans une minute ou passe en météo manuelle\.$/, 'Weather unavailable: $1. Try again in a minute or switch to manual weather.'],
    [/^Calcul automatique avec tes réglages actuels et les prévisions (.*), pour chaque jour à la même heure de départ\. Vent : à 10 m, vers Drummondville, au passage à l'aller\. Les prévisions au-delà de 5 à 7 jours restent indicatives\.$/,
      'Automatic calculation with your current settings and the weather data from $1, for each day at the same departure time. Wind: at 10 m, near Drummondville, on the outbound pass. Forecasts beyond 5 to 7 days remain indicative.'],
    // Hypothèses
    [/^Résistance à l'avancement : coefficients Road Load de l'EPA \((.*)\), F = A \+ B·v \+ C·v²\. A et B \(pneus, mécanique\) suivent la vitesse au sol, le froid et la chaussée ; C·v² \(aéro\) suit la vitesse de l'air et sa densité, ramenée de la référence EPA \(20 °C, 98,21 kPa\)\.$/,
      'Rolling resistance: EPA Road Load coefficients ($1), F = A + B·v + C·v². A and B (tires, drivetrain) follow ground speed, cold and road surface; C·v² (aero) follows air speed and density, scaled from the EPA reference (20 °C, 98.21 kPa).'],
    [/^Calibrage : la cote RNCan autoroute \((\S+) kWh\/100 km à la prise × 90 % de rendement de recharge\) correspond à la conso batterie à (\S+) km\/h stables, à 20 °C et sans vent\. /,
      'Calibration: the NRCan highway rating ($1 kWh/100 km at the plug × 90% charging efficiency) corresponds to battery consumption at a steady $2 km/h, at 20 °C and with no wind. '],
    [/Avec les coefficients EPA, le facteur appliqué \((\S+) %\) est la moyenne entre la physique EPA pure \(100 %\) et ce recalage RNCan \((\S+) %\)\./,
      'With the EPA coefficients, the factor applied ($1%) is the average of the pure EPA physics (100%) and this NRCan calibration ($2%).'],
    [/Facteur de calibrage : (\S+) %\./, 'Calibration factor: $1%.'],
    [/^Physique par tronçon de 400 m : aéro \(densité de l'air selon température, pression et humidité ; vent de face, arrière et de travers\), roulement \(pneus d'hiver \+15 %, froid, chaussée mouillée \+15 %, enneigée \+45 %\), pentes \(régénération à 65 %\), chauffage \((thermopompe|résistif)\), climatisation et accessoires\.$/,
      (m, h) => 'Physics per 400 m segment: aero (air density from temperature, pressure and humidity; head, tail and cross winds), rolling resistance (winter tires +15%, cold, wet road +15%, snowy +45%), grades (65% regeneration), heating (' + (h === 'résistif' ? 'resistive' : 'heat pump') + '), A/C and accessories.'],
    [/^Recharge : courbe générique \(pleine puissance de 10 à 35 %, puis décroissante\), limitée par la borne, avec 10 % de pertes\. Puissance des bornes selon la base RNCan\/AFDC, sinon OpenStreetMap \(50 kW si inconnue\)\. Véhicule (.*)\. Puissance partagée et files d'attente non simulées\.$/,
      (m, v) => 'Charging: generic curve (full power from 10 to 35%, then tapering), limited by the charger, with 10% losses. Charger power from the NRCan/AFDC database, otherwise OpenStreetMap (50 kW if unknown). Vehicle ' +
        v.replace(/^800 V : Superchargeurs plafonnés à environ 130 kW, vieilles bornes 50 kW à 85 %$/, '800 V: Superchargers capped at about 130 kW, old 50 kW chargers at 85%')
         .replace(/^400 V : bornes de plus de 200 kW plafonnées à environ 200 kW \(Recharge Sprint : 140 kW\)$/, '400 V: chargers above 200 kW capped at about 200 kW (Recharge Sprint: 140 kW)') +
        '. Shared power and queues are not simulated.'],
    [/^Vitesses : (\S+) km\/h sur l'A-30 et l'A-20, 105 km\/h sur l'A-10, 90 km\/h sur l'A-15 et le pont Samuel-De Champlain, vitesse OSRM en ville\. Sans trafic\.$/,
      'Speeds: $1 km/h on Hwy 30 and Hwy 20, 105 km/h on Hwy 10, 90 km/h on Hwy 15 and the Samuel-De Champlain Bridge, OSRM speed in town. No traffic.'],
    [/^Validation sur 25 essais réels du Défi 500 km, dont l'EV5 et le Bolt 2027 \(température seulement, sans vent\) : conso \+1,1 % en moyenne, écart absolu moyen 5,8 % \(6,1 % sans les coefficients EPA\), temps du Défi à environ 6 min près en moyenne\.$/,
      'Validation on 25 real 500 km Challenge tests, including the EV5 and the 2027 Bolt (temperature only, no wind): consumption +1.1% on average, mean absolute deviation 5.8% (6.1% without the EPA coefficients), Challenge time within about 6 min on average.'],
    // Trajet sans arrêt
    [/^Impossible sans arrêt avec ces conditions, même à 70 km\/h\.$/, 'Not possible without stopping in these conditions, even at 70 km/h.'],
    [/^Il manquerait environ (\S+) points de % à l'arrivée \(réserve (\S+) % incluse\)\. Le plan avec recharge ci-dessus est le plus rapide ; un seul arrêt court à mi-parcours suffit souvent\.$/,
      'About $1 percentage points would be missing at arrival ($2% reserve included). The plan with charging above is the fastest; a single short stop halfway is often enough.'],
    [/^Vitesse autoroute maximale sans recharge(, en partant à 100 %)?, avec (\S+) % de réserve à l'arrivée$/,
      (m, f, r) => 'Maximum highway speed without charging' + (f ? ', starting at 100%' : '') + ', with a ' + r + '% reserve at arrival'],
    [/À la vitesse choisie, sans recharge, la batterie serait vide vers le km (\S+) sur (\S+)\./, 'At the chosen speed, with no charging, the battery would be empty around km $1 of $2.'],
    [/À la vitesse choisie, sans recharge, tu arriverais à (\S+) %\./, 'At the chosen speed, with no charging, you would arrive at $1%.'],
    [/Le temps de route s'allonge, mais sans arrêt\./, 'Driving time gets longer, but with no stop.'],
    [/Sous 90 km\/h, reste dans la voie de droite \(minimum légal 60 km\/h sur l'autoroute\)\./, 'Below 90 km/h, stay in the right lane (legal minimum 60 km/h on the highway).'],
    [/ ?insuffisant seul/g, ' not enough alone'], [/arrivée possible à (\S+) %/g, 'possible arrival at $1%'], [/arrivée à (\S+) %/g, 'arrival at $1%'],
    [/^Autres leviers à (\S+) km\/h$/, 'Other levers at $1 km/h'],
    [/^Partir à (\S+) \(météo plus favorable\)$/, 'Leave at $1 (more favorable weather)'],
    // Cartes, infobulles
    [/^Arrêt (\d+) \((aller|retour)\) : /, (m, n, s) => 'Stop ' + n + ' (' + (s === 'aller' ? 'outbound' : 'return') + '): '],
    [/^Arrêt (\d+) : /, 'Stop $1: '], [/\(supposé\)/g, '(assumed)'], [/ · exclue/g, ' · excluded'],
    // Nombres de pas dans le pied de page
    [/^(\S+) km · (\d+ h \d+) · (\d+) arrêts?$/, (m, km, t, n) => km + ' km · ' + t + ' · ' + n + (+n > 1 ? ' stops' : ' stop')],
  ];

  const SKIP = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEXTAREA']);
  const made = new WeakMap();
  function tx(s) {
    const m = s.match(/^(\s*)([\s\S]*?)(\s*)$/); if (!m || !m[2]) return s;
    let core = m[2];
    if (Object.prototype.hasOwnProperty.call(EXACT, core)) core = EXACT[core];
    else for (const [re, to] of RX) core = core.replace(re, to);
    core = core.replace(/(\d) %/g, '$1%').replace(/\s+:(?=\s|$)/g, ':');
    return (core[0] === ':' ? '' : m[1]) + core + m[3];
  }
  function node(n) {
    if (n.nodeType === 3) {
      const p = n.parentNode; if (p && SKIP.has(p.nodeName)) return;
      if (made.get(n) === n.nodeValue) return;
      const v = tx(n.nodeValue);
      if (v !== n.nodeValue) { n.nodeValue = v; made.set(n, v); }
    } else if (n.nodeType === 1) {
      if (SKIP.has(n.nodeName)) return;
      for (const a of ['title', 'aria-label', 'placeholder', 'alt']) {
        const v = n.getAttribute(a); if (v) { const t = tx(v); if (t !== v) n.setAttribute(a, t); }
      }
      for (let c = n.firstChild; c; c = c.nextSibling) node(c);
    }
  }
  let busy = false;
  const mo = new MutationObserver(list => {
    if (busy) return; busy = true;
    try {
      for (const r of list) {
        if (r.type === 'characterData') node(r.target);
        else if (r.type === 'attributes') node(r.target);
        else r.addedNodes.forEach(node);
      }
    } finally { busy = false; mo.takeRecords(); }
  });
  function start() {
    node(document.body);
    document.title = tx(document.title);
    mo.observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ['title', 'aria-label', 'placeholder'] });
  }
  if (document.body) start(); else document.addEventListener('DOMContentLoaded', start);
})();
