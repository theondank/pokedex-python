/*
 * Arène de combat. Le serveur (battle/engine.py) calcule le tour et renvoie la liste des
 * évènements (envoi, attaque, coup, K.O.…) avec le HTML du nouvel état. Ce script joue les
 * évènements un par un (texte, animations, sons), puis remplace les zones [data-sync].
 * Sans JavaScript, les formulaires restent de simples POST et la page se recharge.
 */
(() => {
  const racine = document.getElementById("pk-combat");
  if (!racine) return;

  const son = window.PkSon;
  const reduit = window.matchMedia("(prefers-reduced-motion: reduce)");
  const ecran = racine.querySelector(".pk-ecran");
  const scene = racine.querySelector(".pk-scene");
  const effets = racine.querySelector("[data-effets]");
  const dialogue = racine.querySelector("[data-dialogue]");
  const annonce = racine.querySelector("[data-annonce]");
  const intro = JSON.parse(document.getElementById("pk-intro")?.textContent || "[]");
  const CLE_OPTIONS = "pk-combat-options";
  const FORMES = {
    fire: "braise", electric: "eclair", water: "bulle", ice: "cristal", grass: "feuille", bug: "feuille",
    psychic: "anneau", fairy: "anneau", ghost: "ombre", dark: "ombre", poison: "ombre",
  };
  const options = lireOptions();
  const manette = { precedent: [], pad: null, active: false };
  let occupe = false;
  let suite = null;
  let dernierChoix = 0;

  const $ = (selecteur) => racine.querySelector(selecteur);
  const camp = (i) => $(`[data-camp="${i}"]`);
  const sprite = (i) => camp(i).querySelector("[data-sprite]");
  const hud = (i) => $(`[data-hud="${i}"]`);
  const texte = () => $('[data-sync="dialogue"]');
  const duree = (ms) => (reduit.matches ? Math.min(ms, 120) : ms) / options.vitesse;
  const pause = (ms) => new Promise((fin) => setTimeout(fin, duree(ms)));

  function lireOptions() {
    const defaut = { son: true, musique: true, vitesse: 1, filtre: false };
    try {
      return { ...defaut, ...JSON.parse(localStorage.getItem(CLE_OPTIONS) || "{}") };
    } catch {
      return defaut;
    }
  }

  function ecrireOptions() {
    try {
      localStorage.setItem(CLE_OPTIONS, JSON.stringify(options));
    } catch {
      /* stockage indisponible : les options restent valables pour cette page */
    }
  }

  /* ---------- Boîte de dialogue ---------- */

  async function ecrire(message, { attendreSuite = true } = {}) {
    const zone = texte();
    annonce.textContent = message;
    dialogue.classList.remove("pk-dialogue--attente");
    if (reduit.matches) {
      zone.textContent = message;
    } else {
      let interrompu = false;
      suite = () => { interrompu = true; };
      for (let i = 1; i <= message.length && !interrompu; i++) {
        zone.textContent = message.slice(0, i);
        if (i % 2) son.texte();
        await new Promise((fin) => setTimeout(fin, 22 / options.vitesse));
      }
      zone.textContent = message;
      suite = null;
    }
    if (attendreSuite) await attendre(Math.max(700, message.length * 24));
  }

  function attendre(ms) {
    dialogue.classList.add("pk-dialogue--attente");
    return new Promise((resolve) => {
      let minuteur = null;
      const fin = () => {
        clearTimeout(minuteur);
        suite = null;
        dialogue.classList.remove("pk-dialogue--attente");
        resolve();
      };
      minuteur = setTimeout(fin, duree(ms));
      suite = fin;
    });
  }

  function avancer() {
    if (!suite) return;
    son.curseur();
    suite();
  }

  /* ---------- Plaques de PV ---------- */

  function niveauPv(pv, max) {
    if (pv / max > 0.5) return "haut";
    return pv / max > 0.2 ? "moyen" : "bas";
  }

  function majBarre(barre, pv, max) {
    if (!barre) return;
    barre.style.width = `${pv > 0 ? Math.max(1, (pv * 100) / max) : 0}%`;
    barre.className = `pk-pv-barre pk-pv--${niveauPv(pv, max)}`;
  }

  function changerType(element, type) {
    if (!element) return;
    [...element.classList].filter((c) => c.startsWith("type-")).forEach((c) => element.classList.remove(c));
    element.classList.add(`type-${type}`);
  }

  function majHud(i, fighter) {
    const plaque = hud(i);
    if (!plaque) return;
    changerType(plaque, fighter.types[0]);
    plaque.querySelector("[data-hud-nom]").textContent = fighter.name;
    plaque.querySelector("[data-hud-types]").innerHTML = fighter.types
      .map((t) => `<svg class="type-${t}" aria-hidden="true" focusable="false"><use href="#type-icon-${t}"></use></svg>`)
      .join("");
    majBarre(plaque.querySelector("[data-pv-barre]"), fighter.hp, fighter.max_hp);
    const chiffre = plaque.querySelector("[data-pv-chiffre]");
    const max = plaque.querySelector("[data-pv-max]");
    if (chiffre) chiffre.textContent = fighter.hp;
    if (max) max.textContent = fighter.max_hp;
  }

  function cacherHud(i) {
    hud(i)?.classList.add("pk-hud--cache");
  }

  function montrerHud(i) {
    const plaque = hud(i);
    if (!plaque) return;
    plaque.classList.remove("pk-hud--cache");
    plaque.animate(
      [{ transform: `translateX(${i ? -24 : 24}%)`, opacity: 0 }, { transform: "none", opacity: 1 }],
      { duration: duree(300), easing: "cubic-bezier(.2,.8,.2,1)" },
    );
  }

  function animerPv(i, depuis, vers, max) {
    const plaque = hud(i);
    const barre = plaque?.querySelector("[data-pv-barre]");
    const chiffre = plaque?.querySelector("[data-pv-chiffre]");
    const total = duree(450 + (1100 * Math.abs(depuis - vers)) / max);
    return new Promise((resolve) => {
      const debut = performance.now();
      const etape = (maintenant) => {
        const avancee = Math.min(1, (maintenant - debut) / total);
        const pv = Math.round(depuis + (vers - depuis) * avancee);
        majBarre(barre, pv, max);
        if (chiffre) chiffre.textContent = pv;
        if (avancee < 1) requestAnimationFrame(etape);
        else resolve();
      };
      requestAnimationFrame(etape);
    });
  }

  /* ---------- Effets visuels ---------- */

  function centre(element) {
    const boite = scene.getBoundingClientRect();
    const r = element.getBoundingClientRect();
    return { x: r.left + r.width / 2 - boite.left, y: r.top + r.height * 0.58 - boite.top };
  }

  function creer(classe, type, x = 0, y = 0) {
    const element = document.createElement("span");
    element.className = type ? `${classe} type-${type}` : classe;
    element.style.left = `${x}px`;
    element.style.top = `${y}px`;
    effets.append(element);
    return element;
  }

  function vibrer(fort) {
    if (reduit.matches) return;
    navigator.vibrate?.(fort ? 70 : 30);
    manette.pad?.vibrationActuator?.playEffect?.("dual-rumble", {
      duration: fort ? 220 : 120,
      strongMagnitude: fort ? 0.8 : 0.4,
      weakMagnitude: 0.3,
    });
  }

  function secouer() {
    if (reduit.matches) return;
    scene.animate(
      [
        { transform: "none" },
        { transform: "translate(-1.4%, 0.8%)" },
        { transform: "translate(1.4%, -0.6%)" },
        { transform: "translate(-0.8%, 0.4%)" },
        { transform: "none" },
      ],
      { duration: duree(340), easing: "linear" },
    );
  }

  function eclats(type, point) {
    const choc = creer("pk-impact", type, point.x, point.y);
    choc.animate(
      [{ transform: "scale(.2) rotate(0deg)", opacity: 1 }, { transform: "scale(1.15) rotate(28deg)", opacity: 0 }],
      { duration: duree(380), easing: "ease-out" },
    ).onfinish = () => choc.remove();
    if (reduit.matches) return;
    const forme = FORMES[type] || "carre";
    const largeur = scene.clientWidth;
    for (let k = 0; k < 10; k++) {
      const angle = (k / 10) * Math.PI * 2 + Math.random() * 0.5;
      const distance = (0.07 + Math.random() * 0.08) * largeur;
      const monte = forme === "braise" ? -distance * 0.7 : 0;
      const particule = creer(`pk-particule pk-particule--${forme}`, type, point.x, point.y);
      particule.animate(
        [
          { transform: "translate(0, 0) scale(1)", opacity: 1 },
          {
            transform: `translate(${Math.cos(angle) * distance}px, ${Math.sin(angle) * distance + monte}px) scale(.3) rotate(${Math.random() * 360}deg)`,
            opacity: 0,
          },
        ],
        { duration: duree(520 + Math.random() * 260), easing: "cubic-bezier(.1,.7,.3,1)" },
      ).onfinish = () => particule.remove();
    }
  }

  function chargerImage(image, source, nom) {
    image.alt = nom;
    if (image.src === source && image.complete) return Promise.resolve();
    return new Promise((resolve) => {
      const fini = () => resolve();
      image.addEventListener("load", fini, { once: true });
      image.addEventListener("error", fini, { once: true });
      setTimeout(fini, 2500);
      image.src = source;
    });
  }

  async function lancerBalle(i) {
    const boite = scene.getBoundingClientRect();
    const cible = centre(sprite(i));
    const depart = i === 0
      ? { x: boite.width * -0.04, y: boite.height * 0.62 }
      : { x: boite.width * 1.04, y: boite.height * 0.04 };
    const balle = creer("pk-balle", null, depart.x, depart.y);
    balle.innerHTML = '<svg viewBox="0 0 32 32"><use href="#pk-balle"></use></svg>';
    const dx = cible.x - depart.x;
    const dy = cible.y - depart.y;
    son.lancer();
    await balle.animate(
      [
        { transform: "translate(0, 0) rotate(0deg)", easing: "ease-out" },
        { transform: `translate(${dx * 0.5}px, ${dy * 0.5 - boite.height * 0.22}px) rotate(${i ? -400 : 400}deg)`, easing: "ease-in" },
        { transform: `translate(${dx}px, ${dy}px) rotate(${i ? -760 : 760}deg)` },
      ],
      { duration: duree(560) },
    ).finished;
    balle.remove();
    son.envoi();
    const eclair = creer("pk-pop", null, cible.x, cible.y);
    eclair.animate([{ transform: "scale(.2)", opacity: 1 }, { transform: "scale(1.6)", opacity: 0 }], { duration: duree(320), easing: "ease-out" })
      .onfinish = () => eclair.remove();
  }

  /* ---------- Évènements du moteur ---------- */

  async function envoi(evenement) {
    const i = evenement.side;
    const fighter = evenement.fighter;
    const image = sprite(i);
    camp(i).classList.remove("pk-camp--ko");
    changerType(camp(i).querySelector("[data-socle]"), fighter.types[0]);
    changerType($(i === 1 ? "[data-ciel]" : "[data-sol]"), fighter.types[0]);
    majHud(i, fighter);
    cacherHud(i);
    image.getAnimations().forEach((a) => a.cancel());
    image.style.opacity = "0";
    image.dataset.id = fighter.id;
    const ecriture = ecrire(evenement.text, { attendreSuite: false });
    await Promise.all([chargerImage(image, i === 0 ? fighter.sprite_back : fighter.sprite, fighter.name), lancerBalle(i)]);
    son.cri(fighter.id);
    image.style.opacity = "";
    await image.animate(
      [
        { transform: "scale(.1)", filter: "brightness(6)" },
        { transform: "scale(1.08)", filter: "brightness(2)", offset: 0.7 },
        { transform: "none", filter: "none" },
      ],
      { duration: duree(420), easing: "ease-out" },
    ).finished;
    montrerHud(i);
    await ecriture;
    await attendre(650);
  }

  async function rappel(evenement) {
    const image = sprite(evenement.side);
    await ecrire(evenement.text, { attendreSuite: false });
    son.rappel();
    await image.animate(
      [{ transform: "none", filter: "none", opacity: 1 }, { transform: "scale(.1)", filter: "brightness(6)", opacity: 0 }],
      { duration: duree(380), easing: "ease-in", fill: "forwards" },
    ).finished;
    image.style.opacity = "0";
    image.getAnimations().forEach((a) => a.cancel());
    cacherHud(evenement.side);
    await pause(250);
  }

  async function attaque(evenement) {
    const i = evenement.side;
    const lanceur = sprite(i);
    const cible = sprite(1 - i);
    await ecrire(evenement.text, { attendreSuite: false });
    await pause(200);
    const a = centre(lanceur);
    const b = centre(cible);
    son.attaque(evenement.move_type, evenement.category);
    if (evenement.category === "physical") {
      const elan = lanceur.animate(
        [{ transform: "none" }, { transform: `translate(${(b.x - a.x) * 0.24}px, ${(b.y - a.y) * 0.24}px)`, offset: 0.45 }, { transform: "none" }],
        { duration: duree(420), easing: "ease-in-out" },
      );
      await pause(190);
      eclats(evenement.move_type, b);
      await elan.finished;
    } else {
      lanceur.animate(
        [{ transform: "none" }, { transform: "translateY(-6%)" }, { transform: "none" }],
        { duration: duree(300), easing: "ease-out" },
      );
      const orbe = creer("pk-projectile", evenement.move_type, a.x, a.y);
      await orbe.animate(
        [{ transform: "translate(0, 0) scale(.4)", opacity: 0.3 }, { transform: `translate(${b.x - a.x}px, ${b.y - a.y}px) scale(1)`, opacity: 1 }],
        { duration: duree(440), easing: "cubic-bezier(.5,0,.8,.4)" },
      ).finished;
      orbe.remove();
      eclats(evenement.move_type, b);
    }
    await pause(160);
  }

  async function coup(evenement) {
    const i = evenement.side;
    const fort = evenement.effectiveness > 1 || evenement.critical;
    son.coup(evenement.effectiveness, evenement.critical);
    vibrer(fort);
    if (fort) secouer();
    await sprite(i).animate(
      [{ opacity: 0 }, { opacity: 0, offset: 0.5 }, { opacity: 1, offset: 0.5 }, { opacity: 1 }],
      { duration: duree(140), iterations: 3 },
    ).finished;
    await animerPv(i, evenement.before, evenement.hp, evenement.max_hp);
    const humain = i === 0 || "duo" in racine.dataset;
    if (humain && evenement.hp > 0 && evenement.hp / evenement.max_hp <= 0.2 && evenement.before / evenement.max_hp > 0.2) {
      son.alerte();
    }
    await pause(200);
  }

  async function ko(evenement) {
    const i = evenement.side;
    const image = sprite(i);
    son.cri(image.dataset.id, true);
    await pause(300);
    son.ko();
    await image.animate(
      [
        { transform: "none", clipPath: "inset(0 0 0 0)", opacity: 1 },
        { transform: "translateY(45%)", clipPath: "inset(0 0 45% 0)", opacity: 0 },
      ],
      { duration: duree(560), easing: "ease-in", fill: "forwards" },
    ).finished;
    image.style.opacity = "0";
    image.getAnimations().forEach((a) => a.cancel());
    camp(i).classList.add("pk-camp--ko");
    cacherHud(i);
    await ecrire(evenement.text);
  }

  async function fin(evenement) {
    son.musique(false);
    await ecrire(evenement.text);
  }

  const LECTEURS = {
    send: envoi,
    recall: rappel,
    move: attaque,
    hit: coup,
    faint: ko,
    end: fin,
    text: (evenement) => ecrire(evenement.text),
  };

  async function jouer(evenements) {
    for (const evenement of evenements) {
      const lecteur = LECTEURS[evenement.kind];
      if (lecteur) await lecteur(evenement);
    }
  }

  /* ---------- Synchronisation avec le serveur ---------- */

  function synchroniser(html) {
    const modele = document.createElement("template");
    modele.innerHTML = html;
    const neuf = modele.content.querySelector(".pk-combat");
    if (!neuf) return;
    neuf.querySelectorAll("[data-sync]").forEach((element) => {
      $(`[data-sync="${element.dataset.sync}"]`)?.replaceWith(element);
    });
    ["phase", "tour", "joueur"].forEach((nom) => {
      if (nom in neuf.dataset) racine.dataset[nom] = neuf.dataset[nom];
      else delete racine.dataset[nom];
    });
    [0, 1].forEach((i) => {
      const ko = neuf.querySelector(`[data-camp="${i}"]`).classList.contains("pk-camp--ko");
      camp(i).classList.toggle("pk-camp--ko", ko);
      if (ko) cacherHud(i);
    });
    document.title = racine.dataset.phase === "over" ? "Combat terminé · Pokédex" : "Combat en cours · Pokédex";
  }

  async function montrerFin() {
    const ecranFin = $('[data-sync="fin"]');
    if (!ecranFin) return;
    ecranFin.hidden = false;
    ecranFin.animate([{ opacity: 0 }, { opacity: 1 }], { duration: duree(500), easing: "ease-out" });
    ecranFin.querySelectorAll("li").forEach((li, k) => {
      li.animate([{ transform: "translateY(30%)", opacity: 0 }, { transform: "none", opacity: 1 }], {
        duration: duree(420),
        delay: duree(250 + k * 90),
        easing: "cubic-bezier(.2,.8,.2,1.2)",
        fill: "backwards",
      });
    });
    if (ecranFin.classList.contains("pk-fin--victoire")) son.victoire();
    else son.defaite();
    ecranFin.querySelector("button, a")?.focus({ preventScroll: true });
  }

  async function apresSynchro() {
    if (racine.dataset.phase === "over") {
      await montrerFin();
      return;
    }
    ouvrir(racine.dataset.phase === "replace" ? "relais" : "attaques", false);
    await ecrire(texte().textContent, { attendreSuite: false });
    focaliser();
  }

  function verrouiller(etat) {
    occupe = etat;
    racine.classList.toggle("pk-occupe", etat);
    const pupitre = $(".pk-pupitre");
    if (pupitre) pupitre.inert = etat;
  }

  async function envoyer(formulaire, bouton) {
    const corps = new FormData(formulaire);
    if (bouton?.name) corps.append(bouton.name, bouton.value);
    const liste = boutonsVisibles();
    dernierChoix = Math.max(0, liste.indexOf(bouton));
    verrouiller(true);
    son.valider();
    try {
      const reponse = await fetch(formulaire.action, {
        method: "POST",
        body: corps,
        headers: { "X-Requested-With": "fetch" },
        credentials: "same-origin",
      });
      const donnees = await reponse.json();
      if (!reponse.ok) throw Object.assign(new Error(donnees.erreur), { serveur: true });
      await jouer(donnees.events);
      synchroniser(donnees.html);
      if (!donnees.events.length) {
        $(".pk-commandes")?.animate(
          [{ opacity: 0, transform: "translateY(0.5rem)" }, { opacity: 1, transform: "none" }],
          { duration: duree(280), easing: "ease-out" },
        );
      }
      verrouiller(false);
      await apresSynchro();
    } catch (erreur) {
      verrouiller(false);
      const message = erreur.serveur && erreur.message
        ? erreur.message
        : "La connexion a été perdue. Recharge la page pour reprendre le combat.";
      await ecrire(message, { attendreSuite: false });
    }
  }

  racine.addEventListener("submit", (ev) => {
    const formulaire = ev.target;
    if (!formulaire.matches("[data-combat-form]")) return;
    ev.preventDefault();
    if (!occupe) void envoyer(formulaire, ev.submitter);
  });

  /* ---------- Pupitre : panneaux et navigation ---------- */

  function boutonsVisibles() {
    return [...racine.querySelectorAll(".pk-pupitre [data-nav]")].filter((b) => b.offsetParent !== null && !b.disabled);
  }

  function focaliser(index = dernierChoix) {
    const actif = document.activeElement;
    if (actif && actif !== document.body && !$(".pk-pupitre")?.contains(actif) && !actif.closest(".pk-depart")) return;
    const liste = boutonsVisibles();
    (liste[index] || liste[0])?.focus({ preventScroll: true });
  }

  function ouvrir(vue, sonore = true) {
    const commandes = $(".pk-commandes");
    if (!commandes || !commandes.querySelector(`[data-panneau="${vue}"]`)) return;
    commandes.dataset.vue = vue;
    if (sonore) {
      son[vue === "attaques" ? "retour" : "valider"]();
      focaliser(0);
    }
  }

  function deplacer(touche) {
    const liste = boutonsVisibles();
    const actuel = document.activeElement;
    if (!liste.includes(actuel)) {
      liste[0]?.focus();
      return;
    }
    const sens = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] }[touche];
    const r = actuel.getBoundingClientRect();
    let meilleur = null;
    let score = Infinity;
    for (const bouton of liste) {
      if (bouton === actuel) continue;
      const q = bouton.getBoundingClientRect();
      const dx = q.left + q.width / 2 - (r.left + r.width / 2);
      const dy = q.top + q.height / 2 - (r.top + r.height / 2);
      const avance = dx * sens[0] + dy * sens[1];
      if (avance <= 1) continue;
      const valeur = avance + 2 * (Math.abs(dx * sens[1]) + Math.abs(dy * sens[0]));
      if (valeur < score) {
        score = valeur;
        meilleur = bouton;
      }
    }
    if (meilleur) {
      meilleur.focus();
      son.curseur();
    }
  }

  function toucher(cle, cible) {
    if (racine.classList.contains("pk-avant-depart")) {
      if (cle === "Enter" || cle === " ") {
        void commencer();
        return true;
      }
      return false;
    }
    if (occupe) {
      if (cle === "Enter" || cle === " ") {
        avancer();
        return true;
      }
      return false;
    }
    if (cle === "Escape") {
      const commandes = $(".pk-commandes");
      if (commandes && commandes.dataset.vue !== "attaques" && racine.dataset.phase === "choice") {
        ouvrir("attaques");
        return true;
      }
      return false;
    }
    if (cle.startsWith("Arrow") && (cible.closest?.(".pk-pupitre") || cible === document.body)) {
      deplacer(cle);
      return true;
    }
    return false;
  }

  racine.addEventListener("click", (ev) => {
    const bouton = ev.target.closest("[data-ouvrir], [data-fermer], [data-commencer]");
    if (bouton?.matches("[data-ouvrir]")) ouvrir(bouton.dataset.ouvrir);
    else if (bouton?.matches("[data-fermer]")) ouvrir("attaques");
    else if (bouton?.matches("[data-commencer]")) void commencer();
    else if (ev.target.closest(".pk-ecran") && !ev.target.closest("button, a")) avancer();
  });

  document.addEventListener("keydown", (ev) => {
    if (ev.altKey || ev.ctrlKey || ev.metaKey) return;
    if (ev.target.closest?.("input, textarea, select")) return;
    if (toucher(ev.key, ev.target)) ev.preventDefault();
  });

  /* ---------- Manette ---------- */

  function sonder() {
    const pad = [...(navigator.getGamepads?.() || [])].find((p) => p?.connected);
    if (!pad) {
      manette.active = false;
      manette.pad = null;
      return;
    }
    manette.pad = pad;
    const presse = pad.buttons.map((b) => b.pressed);
    const [ax = 0, ay = 0] = pad.axes;
    presse[12] ||= ay < -0.6;
    presse[13] ||= ay > 0.6;
    presse[14] ||= ax < -0.6;
    presse[15] ||= ax > 0.6;
    const nouveau = (i) => presse[i] && !manette.precedent[i];
    const cible = document.activeElement || document.body;
    if (nouveau(0) || nouveau(9)) {
      if (!toucher("Enter", cible) && cible.matches?.("[data-nav], .pk-fin button, .pk-fin a")) cible.click();
      else if (!occupe && !boutonsVisibles().includes(cible)) focaliser(0);
    }
    if (nouveau(1)) toucher("Escape", cible);
    [[12, "ArrowUp"], [13, "ArrowDown"], [14, "ArrowLeft"], [15, "ArrowRight"]].forEach(([i, cle]) => {
      if (nouveau(i)) toucher(cle, boutonsVisibles().includes(cible) ? cible : document.body);
    });
    manette.precedent = presse;
    requestAnimationFrame(sonder);
  }

  window.addEventListener("gamepadconnected", () => {
    $("[data-manette]").hidden = false;
    if (!manette.active) {
      manette.active = true;
      requestAnimationFrame(sonder);
    }
  });

  window.addEventListener("gamepaddisconnected", () => {
    if (![...(navigator.getGamepads?.() || [])].some(Boolean)) $("[data-manette]").hidden = true;
  });

  /* ---------- Options de l'émulateur ---------- */

  function majOption(bouton) {
    const nom = bouton.dataset.option;
    let actif = Boolean(options[nom]);
    if (nom === "vitesse") actif = options.vitesse === 2;
    if (nom === "plein-ecran") actif = document.fullscreenElement === racine;
    bouton.setAttribute("aria-pressed", String(actif));
  }

  function appliquerOptions() {
    son.effets(options.son);
    ecran.classList.toggle("pk-ecran--lcd", options.filtre);
    const enJeu = !racine.classList.contains("pk-avant-depart") && racine.dataset.phase !== "over";
    son.musique(options.musique && enJeu);
  }

  const barreOptions = $("[data-options]");
  barreOptions.hidden = false;
  if (!racine.requestFullscreen) barreOptions.querySelector('[data-option="plein-ecran"]').remove();
  barreOptions.querySelectorAll("[data-option]").forEach(majOption);
  barreOptions.addEventListener("click", (ev) => {
    const bouton = ev.target.closest("[data-option]");
    if (!bouton) return;
    const nom = bouton.dataset.option;
    son.activer();
    if (nom === "plein-ecran") {
      if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
      else racine.requestFullscreen().catch(() => {});
      return;
    }
    if (nom === "vitesse") options.vitesse = options.vitesse === 2 ? 1 : 2;
    else options[nom] = !options[nom];
    ecrireOptions();
    majOption(bouton);
    appliquerOptions();
    son.curseur();
  });
  document.addEventListener("fullscreenchange", () => {
    const bouton = barreOptions.querySelector('[data-option="plein-ecran"]');
    if (bouton) majOption(bouton);
  });

  /* ---------- Départ et introduction ---------- */

  async function transition() {
    const volets = document.createElement("div");
    volets.className = "pk-volets";
    volets.innerHTML = "<span></span>".repeat(8);
    effets.append(volets);
    const flash = creer("pk-flash");
    son.transition();
    await flash.animate(
      [{ opacity: 0 }, { opacity: 1 }, { opacity: 0 }, { opacity: 1 }, { opacity: 0 }],
      { duration: duree(420), easing: "steps(4, jump-none)" },
    ).finished;
    flash.remove();
    await Promise.all([...volets.children].map((bande, k) => bande.animate(
      [{ transform: "none" }, { transform: `translateX(${k % 2 ? 101 : -101}%)` }],
      { duration: duree(420), delay: duree(k * 45), easing: "cubic-bezier(.6,0,.4,1)", fill: "forwards" },
    ).finished));
    volets.remove();
  }

  async function entreeCamps() {
    await Promise.all([0, 1].map((i) => camp(i).animate(
      [{ transform: `translateX(${i ? -150 : 150}%)` }, { transform: "none" }],
      { duration: duree(900), easing: "cubic-bezier(.15,.75,.25,1)" },
    ).finished));
  }

  async function commencer() {
    if (!racine.classList.contains("pk-avant-depart")) return;
    son.activer();
    const invite = texte().textContent;
    if (intro.length) {
      [0, 1].forEach((i) => {
        sprite(i).style.opacity = "0";
        cacherHud(i);
      });
      texte().textContent = "";
    }
    racine.classList.remove("pk-avant-depart");
    appliquerOptions();
    verrouiller(true);
    if (intro.length) {
      await transition();
      await entreeCamps();
      await jouer(intro);
    }
    verrouiller(false);
    if (racine.dataset.phase === "over") {
      await montrerFin();
      return;
    }
    await ecrire(invite, { attendreSuite: false });
    focaliser(0);
  }

  ouvrir(racine.dataset.phase === "replace" ? "relais" : "attaques", false);
  [0, 1].forEach((i) => {
    if (camp(i).classList.contains("pk-camp--ko")) cacherHud(i);
  });
  appliquerOptions();
  if (racine.dataset.phase === "over") {
    racine.classList.remove("pk-avant-depart");
  } else {
    $("[data-commencer]")?.focus({ preventScroll: true });
  }
})();
