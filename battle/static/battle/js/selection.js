/*
 * Préparation du combat (FIGHT-3) : la liste « Équipe » s'applique dès qu'on la change.
 * Sans ce fichier, le bouton « Choisir » envoie le formulaire.
 */
(() => {
  document.querySelectorAll("[data-sans-js]").forEach((bouton) => { bouton.hidden = true; });

  document.querySelectorAll("[data-choix-equipe]").forEach((liste) => {
    liste.addEventListener("change", () => {
      const champ = document.createElement("input");
      champ.type = "hidden";
      champ.name = "choisir";
      champ.value = liste.dataset.choixEquipe;
      liste.form.append(champ);
      liste.form.submit();
    });
  });
})();
