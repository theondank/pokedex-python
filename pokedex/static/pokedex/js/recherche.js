/*
 * Suggestions de recherche (SEARCH-2).
 * Le formulaire de la barre de navigation fonctionne sans ce fichier ;
 * ce script ajoute la liste déroulante alimentée par la vue JSON.
 */
(() => {
  const formulaire = document.querySelector("[data-suggestions-url]");
  if (!formulaire) return;

  const champ = formulaire.querySelector('[role="combobox"]');
  const liste = document.getElementById(champ.getAttribute("aria-controls"));
  const statut = document.getElementById("pk-suggestions-statut");
  const url = formulaire.dataset.suggestionsUrl;
  const DELAI = 150;

  let actif = -1;
  let minuteur;
  let requete;

  function ouvrir() {
    liste.hidden = false;
    champ.setAttribute("aria-expanded", "true");
  }

  function fermer() {
    liste.hidden = true;
    champ.setAttribute("aria-expanded", "false");
    champ.removeAttribute("aria-activedescendant");
    actif = -1;
  }

  function surligner(texte, q) {
    const fragment = document.createDocumentFragment();
    const debut = texte.toLowerCase().indexOf(q.toLowerCase());
    if (debut < 0) {
      fragment.append(texte);
      return fragment;
    }
    const mark = document.createElement("mark");
    mark.textContent = texte.slice(debut, debut + q.length);
    fragment.append(texte.slice(0, debut), mark, texte.slice(debut + q.length));
    return fragment;
  }

  function option(id, lien) {
    const li = document.createElement("li");
    li.id = id;
    li.setAttribute("role", "option");
    li.setAttribute("aria-selected", "false");
    lien.tabIndex = -1;
    li.append(lien);
    return li;
  }

  function suggestion(pokemon, q, index) {
    const lien = document.createElement("a");
    lien.className = "pk-suggestion";
    lien.href = pokemon.url;

    const image = document.createElement("img");
    image.src = pokemon.sprite;
    image.alt = "";
    image.width = 40;
    image.height = 40;
    image.loading = "lazy";

    const numero = document.createElement("span");
    numero.className = "pk-suggestion-numero";
    numero.textContent = "N° " + String(pokemon.id).padStart(3, "0");

    const nom = document.createElement("span");
    nom.className = "pk-suggestion-nom";
    const francais = document.createElement("span");
    francais.append(surligner(pokemon.nom_fr, q));
    nom.append(francais);

    const parNomAnglais = !pokemon.nom_fr.toLowerCase().includes(q.toLowerCase())
      && pokemon.nom.toLowerCase().includes(q.toLowerCase());
    if (parNomAnglais) {
      const anglais = document.createElement("small");
      anglais.append(surligner(pokemon.nom, q));
      nom.append(anglais);
    }

    lien.append(image, numero, nom);
    return option("pk-suggestion-" + index, lien);
  }

  function afficher(resultats, q) {
    liste.replaceChildren();
    actif = -1;
    champ.removeAttribute("aria-activedescendant");

    if (resultats.length === 0) {
      const vide = document.createElement("li");
      vide.className = "pk-suggestions-vide";
      vide.setAttribute("role", "option");
      vide.setAttribute("aria-disabled", "true");
      vide.textContent = "Aucun Pokémon trouvé pour « " + q + " »";
      liste.append(vide);
      statut.textContent = "Aucun Pokémon trouvé";
    } else {
      resultats.forEach((pokemon, index) => liste.append(suggestion(pokemon, q, index)));

      const tous = document.createElement("a");
      tous.className = "pk-suggestions-tous";
      tous.href = formulaire.action + "?q=" + encodeURIComponent(q);
      tous.textContent = "Voir tous les résultats pour « " + q + " »";
      liste.append(option("pk-suggestion-tous", tous));

      const n = resultats.length;
      statut.textContent = n + " suggestion" + (n > 1 ? "s" : "") + ", flèches haut et bas pour parcourir";
    }
    ouvrir();
  }

  async function chercher(q) {
    if (requete) requete.abort();
    requete = new AbortController();
    try {
      const reponse = await fetch(url + "?q=" + encodeURIComponent(q), { signal: requete.signal });
      if (!reponse.ok) return fermer();
      const donnees = await reponse.json();
      if (champ.value.trim() === q) afficher(donnees.resultats, q);
    } catch (erreur) {
      if (erreur.name !== "AbortError") fermer();
    }
  }

  function selectionner(options) {
    options.forEach((o, i) => o.setAttribute("aria-selected", String(i === actif)));
    champ.setAttribute("aria-activedescendant", options[actif].id);
    options[actif].scrollIntoView({ block: "nearest" });
  }

  champ.addEventListener("input", () => {
    clearTimeout(minuteur);
    const q = champ.value.trim();
    if (!q) {
      if (requete) requete.abort();
      fermer();
      return;
    }
    minuteur = setTimeout(() => chercher(q), DELAI);
  });

  champ.addEventListener("keydown", (evenement) => {
    if (liste.hidden) return;
    const options = [...liste.querySelectorAll('[role="option"]:not([aria-disabled="true"])')];

    if (evenement.key === "Escape") {
      evenement.preventDefault();
      fermer();
    } else if (!options.length) {
      return;
    } else if (evenement.key === "ArrowDown" || evenement.key === "ArrowUp") {
      evenement.preventDefault();
      const pas = evenement.key === "ArrowDown" ? 1 : -1;
      actif = (actif + pas + options.length) % options.length;
      selectionner(options);
    } else if (evenement.key === "Enter" && actif >= 0) {
      evenement.preventDefault();
      window.location.href = options[actif].querySelector("a").href;
    }
  });

  champ.addEventListener("focus", () => {
    if (champ.value.trim() && liste.children.length) ouvrir();
  });

  document.addEventListener("click", (evenement) => {
    if (!formulaire.contains(evenement.target)) fermer();
  });
})();
