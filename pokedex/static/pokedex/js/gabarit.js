/*
 * Planche de gabarit de la fiche.
 * Les artworks officiels ont des marges transparentes, différentes pour chaque Pokémon :
 * on recadre la silhouette sur ses pixels visibles pour que ses pieds touchent le sol
 * et que sa tête arrive à la bonne graduation. Sans ce script, l'image d'origine reste affichée.
 */
(() => {
  const scene = document.querySelector(".pk-gabarit-scene");
  if (!scene) return;

  const sujets = scene.querySelector(".pk-gabarit-sujets");
  const humain = scene.querySelector(".pk-humain");
  const image = scene.querySelector("img.pk-silhouette");
  if (!sujets || !humain || !image) return;

  const SEUIL_OPACITE = 20;

  function recadrer(source) {
    const tampon = document.createElement("canvas");
    tampon.width = source.naturalWidth;
    tampon.height = source.naturalHeight;
    const contexte = tampon.getContext("2d");
    contexte.drawImage(source, 0, 0);
    const { data, width, height } = contexte.getImageData(0, 0, tampon.width, tampon.height);

    let haut = height;
    let bas = -1;
    let gauche = width;
    let droite = -1;
    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        if (data[(y * width + x) * 4 + 3] > SEUIL_OPACITE) {
          if (y < haut) haut = y;
          if (y > bas) bas = y;
          if (x < gauche) gauche = x;
          if (x > droite) droite = x;
        }
      }
    }
    if (bas < 0) return null;

    const largeur = droite - gauche + 1;
    const hauteur = bas - haut + 1;
    const toile = document.createElement("canvas");
    toile.width = largeur;
    toile.height = hauteur;
    toile.getContext("2d").drawImage(tampon, gauche, haut, largeur, hauteur, 0, 0, largeur, hauteur);
    toile.className = source.className;
    toile.style.height = source.style.height;
    toile.setAttribute("aria-hidden", "true");
    return toile;
  }

  // Si les deux silhouettes ne tiennent pas en largeur, toute la planche rétrécit :
  // la règle et les deux sujets gardent les mêmes proportions. L'écart entre les deux
  // sujets est fixe : seule la largeur des silhouettes diminue avec la hauteur.
  function ajuster() {
    scene.style.height = "";
    const silhouette = sujets.querySelector(".pk-silhouette");
    const ecart = parseFloat(getComputedStyle(sujets).columnGap) || 0;
    const disponible = sujets.clientWidth - ecart;
    const besoin = humain.getBoundingClientRect().width + silhouette.getBoundingClientRect().width;
    if (besoin > disponible) {
      scene.style.height = Math.floor(scene.getBoundingClientRect().height * disponible / besoin) + "px";
    }
  }

  function demarrer() {
    try {
      const toile = recadrer(image);
      if (toile) image.replaceWith(toile);
    } catch (erreur) {
      return;
    }
    ajuster();
    let minuteur;
    window.addEventListener("resize", () => {
      clearTimeout(minuteur);
      minuteur = setTimeout(ajuster, 100);
    });
  }

  if (image.complete && image.naturalWidth) {
    demarrer();
  } else {
    image.addEventListener("load", demarrer, { once: true });
  }
})();
