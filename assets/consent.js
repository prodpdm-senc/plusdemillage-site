/* Consentement (Loi 25) et balise Google.
   Le stockage d'analyse est refusé par défaut. gtm.js ne charge qu'après un accord,
   retenu dans le navigateur (localStorage). Les signaux publicitaires restent refusés :
   la bannière ne porte que sur la mesure d'audience. */
(function () {
  if (window.__pdmConsent) return;
  window.__pdmConsent = true;

  var ID = "GTM-TZBXMPRD";
  var CLE = "pdm-consent";

  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }
  window.gtag = gtag;

  gtag("consent", "default", {
    ad_storage: "denied",
    ad_user_data: "denied",
    ad_personalization: "denied",
    analytics_storage: "denied",
    functionality_storage: "denied",
    personalization_storage: "denied",
    security_storage: "granted",
    wait_for_update: 500
  });
  gtag("set", "ads_data_redaction", true);

  function lire() {
    try { return localStorage.getItem(CLE); }
    catch (e) { return null; }
  }

  function ecrire(valeur) {
    try { localStorage.setItem(CLE, valeur); }
    catch (e) {}
  }

  var chargee = false;
  function chargerBalise() {
    gtag("consent", "update", { analytics_storage: "granted" });
    if (chargee) return;
    chargee = true;
    var s = document.createElement("script");
    s.async = true;
    s.src = "https://www.googletagmanager.com/gtm.js?id=" + ID;
    document.head.insertBefore(s, document.head.firstChild);
    gtag("js", new Date());
  }

  function fermer() {
    var b = document.getElementById("pdm-consent");
    if (b) b.remove();
  }

  function refuser() {
    ecrire("denied");
    gtag("consent", "update", {
      ad_storage: "denied",
      ad_user_data: "denied",
      ad_personalization: "denied",
      analytics_storage: "denied"
    });
    fermer();
  }

  function accepter() {
    ecrire("granted");
    chargerBalise();
    fermer();
  }

  function anglais() {
    return (document.documentElement.lang || "").toLowerCase().indexOf("en") === 0;
  }

  function afficher() {
    if (document.getElementById("pdm-consent")) return;
    var en = anglais();
    var bandeau = document.createElement("div");
    bandeau.id = "pdm-consent";
    bandeau.className = "pdm-consent";
    bandeau.setAttribute("role", "dialog");
    bandeau.setAttribute("aria-labelledby", "pdm-consent-texte");

    var p = document.createElement("p");
    p.id = "pdm-consent-texte";
    p.appendChild(document.createTextNode(en
      ? "We use cookies to measure visits (Google Analytics). No analytics cookie is set without your consent. "
      : "On utilise des témoins pour mesurer les visites (Google Analytics). Aucun témoin d'analyse n'est déposé sans votre accord. "));
    var lien = document.createElement("a");
    lien.href = en ? "/en/privacy/" : "/confidentialite/";
    lien.textContent = en ? "Privacy" : "Confidentialité";
    p.appendChild(lien);
    p.appendChild(document.createTextNode("."));

    var actions = document.createElement("div");
    actions.className = "pdm-actions";
    var non = document.createElement("button");
    non.type = "button";
    non.className = "pdm-choix";
    non.textContent = en ? "Refuse" : "Refuser";
    var oui = document.createElement("button");
    oui.type = "button";
    oui.className = "pdm-choix";
    oui.textContent = en ? "Accept" : "Accepter";
    non.addEventListener("click", refuser);
    oui.addEventListener("click", accepter);
    actions.appendChild(non);
    actions.appendChild(oui);

    bandeau.appendChild(p);
    bandeau.appendChild(actions);
    document.body.appendChild(bandeau);
  }

  if (lire() === "granted") chargerBalise();

  function pret() {
    if (lire() !== "granted" && lire() !== "denied") afficher();
    var revoir = document.querySelector(".pdm-revoir");
    if (revoir && !revoir.getAttribute("data-pdm-lie")) {
      revoir.setAttribute("data-pdm-lie", "1");
      revoir.addEventListener("click", afficher);
    }
  }

  if (document.readyState === "loading")
    document.addEventListener("DOMContentLoaded", pret);
  else
    pret();
})();
