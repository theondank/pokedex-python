/*
 * Recherche live de l'éditeur d'équipe (TEAM-3).
 * Même principe que recherche.js (SEARCH-2) : délai de 150 ms et requête précédente annulée.
 * Sans ce fichier, le formulaire et la pagination rechargent la page normalement.
 */
(() => {
  const formulaire = document.querySelector("[data-editeur-recherche]");
  if (!formulaire) return;

  const champ = formulaire.querySelector('input[name="q"]');
  const zone = document.getElementById("pk-resultats-zone");
  const statut = document.getElementById("pk-editeur-statut");
  const DELAI = 150;

  let minuteur;
  let requete;

  function urlPage(params) {
    const texte = params.toString();
    return window.location.pathname + (texte ? "?" + texte : "");
  }

  async function charger(params) {
    if (requete) requete.abort();
    requete = new AbortController();
    const fragment = new URLSearchParams(params);
    fragment.set("fragment", "1");
    zone.classList.add("pk-resultats-zone--chargement");
    try {
      const reponse = await fetch(urlPage(fragment), { signal: requete.signal });
      if (!reponse.ok) throw new Error(reponse.status);
      zone.innerHTML = await reponse.text();
      history.replaceState(null, "", urlPage(params));
      const compte = document.getElementById("pk-resultats-compte");
      statut.textContent = compte ? compte.textContent.trim().replace(/\s+/g, " ") : "";
    } catch (erreur) {
      if (erreur.name !== "AbortError") window.location.href = urlPage(params);
    } finally {
      zone.classList.remove("pk-resultats-zone--chargement");
    }
  }

  champ.addEventListener("input", () => {
    clearTimeout(minuteur);
    const params = new URLSearchParams();
    const q = champ.value.trim();
    if (q) params.set("q", q);
    minuteur = setTimeout(() => charger(params), DELAI);
  });

  formulaire.addEventListener("submit", (evenement) => {
    evenement.preventDefault();
    clearTimeout(minuteur);
    const params = new URLSearchParams();
    const q = champ.value.trim();
    if (q) params.set("q", q);
    charger(params);
  });

  // Pagination sans rechargement
  zone.addEventListener("click", (evenement) => {
    const lien = evenement.target.closest(".pagination a");
    if (!lien) return;
    evenement.preventDefault();
    charger(new URL(lien.href).searchParams);
    formulaire.scrollIntoView({ block: "start", behavior: "smooth" });
  });
})();
