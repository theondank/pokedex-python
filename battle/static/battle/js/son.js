/*
 * Sons du combat, synthétisés avec la Web Audio API : ondes carrées à rapport cyclique réglable,
 * bruit filtré et une boucle musicale originale. Seuls les cris viennent de PokéAPI.
 * Le navigateur n'autorise le son qu'après un geste de l'utilisateur : activer() est appelé au clic
 * sur « Commencer le combat ».
 */
(() => {
  const Contexte = window.AudioContext || window.webkitAudioContext;
  const CRI = (id) => `https://raw.githubusercontent.com/PokeAPI/cries/main/cries/pokemon/latest/${id}.ogg`;
  const etat = { effets: true, musique: false, ondes: {} };
  let ctx = null;
  let busEffets;
  let busMusique;
  let bruit;

  function contexte() {
    if (!Contexte) return null;
    if (!ctx) {
      ctx = new Contexte();
      const maitre = ctx.createGain();
      maitre.gain.value = 0.55;
      maitre.connect(ctx.destination);
      busEffets = ctx.createGain();
      busEffets.gain.value = 0.5;
      busEffets.connect(maitre);
      busMusique = ctx.createGain();
      busMusique.gain.value = 0;
      busMusique.connect(maitre);
      bruit = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
      const donnees = bruit.getChannelData(0);
      for (let i = 0; i < donnees.length; i++) donnees[i] = Math.random() * 2 - 1;
    }
    if (ctx.state === "suspended") ctx.resume();
    return ctx;
  }

  function impulsion(rapport) {
    if (!etat.ondes[rapport]) {
      const n = 32;
      const reel = new Float32Array(n);
      const imaginaire = new Float32Array(n);
      for (let k = 1; k < n; k++) reel[k] = (2 / (k * Math.PI)) * Math.sin(k * Math.PI * rapport);
      etat.ondes[rapport] = ctx.createPeriodicWave(reel, imaginaire);
    }
    return etat.ondes[rapport];
  }

  const midi = (note) => 440 * 2 ** ((note - 69) / 12);

  function ton({ f, f2, debut = 0, quand, duree = 0.1, volume = 0.3, onde = 0.5, bus }) {
    const c = contexte();
    if (!c) return;
    const t = quand ?? c.currentTime + debut;
    const osc = c.createOscillator();
    const enveloppe = c.createGain();
    if (typeof onde === "number") osc.setPeriodicWave(impulsion(onde));
    else osc.type = onde;
    osc.frequency.setValueAtTime(f, t);
    if (f2) osc.frequency.exponentialRampToValueAtTime(f2, t + duree);
    enveloppe.gain.setValueAtTime(0.0001, t);
    enveloppe.gain.exponentialRampToValueAtTime(volume, t + 0.006);
    enveloppe.gain.exponentialRampToValueAtTime(0.0001, t + duree);
    osc.connect(enveloppe).connect(bus || busEffets);
    osc.start(t);
    osc.stop(t + duree + 0.05);
  }

  function souffle({ debut = 0, quand, duree = 0.15, volume = 0.3, frequence = 1800, filtre = "lowpass", bus }) {
    const c = contexte();
    if (!c) return;
    const t = quand ?? c.currentTime + debut;
    const source = c.createBufferSource();
    source.buffer = bruit;
    source.loop = true;
    const passe = c.createBiquadFilter();
    passe.type = filtre;
    passe.frequency.value = frequence;
    const enveloppe = c.createGain();
    enveloppe.gain.setValueAtTime(volume, t);
    enveloppe.gain.exponentialRampToValueAtTime(0.0001, t + duree);
    source.connect(passe).connect(enveloppe).connect(bus || busEffets);
    source.start(t, Math.random() * 0.5);
    source.stop(t + duree + 0.05);
  }

  const effet = (jouer) => (...args) => {
    if (etat.effets && contexte()) jouer(...args);
  };

  const SPECIALES = {
    fire() {
      souffle({ duree: 0.45, volume: 0.35, frequence: 900, filtre: "bandpass" });
      ton({ f: 180, f2: 90, duree: 0.4, volume: 0.1, onde: "sawtooth" });
    },
    water() {
      for (let i = 0; i < 4; i++) ton({ f: 480 + i * 120, f2: 900 + i * 150, debut: i * 0.07, duree: 0.09, volume: 0.14, onde: "sine" });
    },
    electric() {
      for (let i = 0; i < 5; i++) ton({ f: 1400, f2: 300, debut: i * 0.06, duree: 0.06, volume: 0.11, onde: 0.25 });
      souffle({ duree: 0.3, volume: 0.12, frequence: 4000, filtre: "highpass" });
    },
    ice() {
      for (let i = 0; i < 4; i++) ton({ f: 1800 + i * 300, debut: i * 0.05, duree: 0.25, volume: 0.08, onde: "triangle" });
    },
    grass() {
      souffle({ duree: 0.3, volume: 0.2, frequence: 3500, filtre: "highpass" });
      ton({ f: 700, f2: 1100, duree: 0.25, volume: 0.1, onde: "triangle" });
    },
    psychic() {
      ton({ f: 300, f2: 1200, duree: 0.5, volume: 0.13, onde: "sine" });
      ton({ f: 312, f2: 1180, duree: 0.5, volume: 0.1, onde: "sine" });
    },
    dragon() {
      ton({ f: 120, f2: 60, duree: 0.5, volume: 0.18, onde: "sawtooth" });
      souffle({ duree: 0.45, volume: 0.2, frequence: 600 });
    },
    dark() {
      ton({ f: 220, f2: 70, duree: 0.35, volume: 0.18, onde: 0.125 });
    },
    fairy() {
      [1318, 1568, 2093].forEach((f, i) => ton({ f, debut: i * 0.06, duree: 0.2, volume: 0.09, onde: "triangle" }));
    },
  };

  const PAS = 60 / 150 / 4;
  const ACCORDS = [[57, 60, 64], [53, 57, 60], [55, 59, 62], [52, 56, 59]];
  const ARPEGE = [0, 1, 2, 3, 2, 1, 0, 1, 0, 1, 2, 3, 4, 3, 2, 1];
  const MELODIE = [[76, 74], [72, 77], [74, 79], [71, 76]];
  const boucle = { active: false, pas: 0, prochain: 0, minuteur: null };

  function jouerPas(pas, t) {
    const mesure = Math.floor(pas / 16) % 4;
    const p = pas % 16;
    const [a, b, c] = ACCORDS[mesure];
    const notes = [a, b, c, a + 12, b + 12];
    ton({ f: midi(notes[ARPEGE[p]] + 12), quand: t, duree: PAS * 0.9, volume: 0.05, onde: 0.125, bus: busMusique });
    if (p % 2 === 0) {
      ton({ f: midi(a - 12 + (p % 4 === 2 ? 12 : 0)), quand: t, duree: PAS * 1.8, volume: 0.16, onde: "triangle", bus: busMusique });
      souffle({ quand: t, duree: 0.03, volume: 0.04, frequence: 7000, filtre: "highpass", bus: busMusique });
    }
    if (p === 0 || p === 8 || (p === 10 && mesure % 2)) {
      ton({ f: 150, f2: 45, quand: t, duree: 0.12, volume: 0.35, onde: "sine", bus: busMusique });
    }
    if (p === 4 || p === 12) {
      souffle({ quand: t, duree: 0.1, volume: 0.14, frequence: 1800, filtre: "highpass", bus: busMusique });
    }
    if (pas >= 64 && (p === 0 || p === 8)) {
      ton({ f: midi(MELODIE[mesure][p ? 1 : 0]), quand: t, duree: PAS * 7.5, volume: 0.06, onde: 0.25, bus: busMusique });
    }
  }

  function planifier() {
    while (boucle.prochain < ctx.currentTime + 0.12) {
      jouerPas(boucle.pas, boucle.prochain);
      boucle.prochain += PAS;
      boucle.pas = (boucle.pas + 1) % 128;
    }
  }

  function musique(active) {
    etat.musique = active;
    if (!ctx && !active) return;
    const c = contexte();
    if (!c) return;
    if (active && !boucle.active) {
      boucle.active = true;
      boucle.pas = 0;
      boucle.prochain = c.currentTime + 0.05;
      busMusique.gain.cancelScheduledValues(c.currentTime);
      busMusique.gain.setValueAtTime(0.16, c.currentTime);
      boucle.minuteur = setInterval(planifier, 25);
    } else if (!active && boucle.active) {
      boucle.active = false;
      clearInterval(boucle.minuteur);
      busMusique.gain.setTargetAtTime(0, c.currentTime, 0.12);
    }
  }

  function melodie(notes, basse) {
    const t = ctx.currentTime + 0.05;
    const pas = 0.11;
    notes.forEach(([debut, note, longueur = 1]) => ton({ f: midi(note), quand: t + debut * pas, duree: longueur * pas * 0.95, volume: 0.12, onde: 0.25 }));
    basse.forEach(([debut, note, longueur = 1]) => ton({ f: midi(note), quand: t + debut * pas, duree: longueur * pas, volume: 0.2, onde: "triangle" }));
  }

  window.PkSon = {
    activer: () => contexte(),
    effets: (actifs) => { etat.effets = actifs; },
    musique,
    curseur: effet(() => ton({ f: 1320, duree: 0.035, volume: 0.08, onde: 0.25 })),
    valider: effet(() => {
      ton({ f: 990, duree: 0.05, volume: 0.1, onde: 0.25 });
      ton({ f: 1480, debut: 0.05, duree: 0.07, volume: 0.1, onde: 0.25 });
    }),
    retour: effet(() => {
      ton({ f: 880, duree: 0.05, volume: 0.1, onde: 0.25 });
      ton({ f: 590, debut: 0.05, duree: 0.07, volume: 0.1, onde: 0.25 });
    }),
    texte: effet(() => ton({ f: 1046, duree: 0.018, volume: 0.03, onde: 0.5 })),
    transition: effet(() => {
      ton({ f: 200, f2: 1600, duree: 0.5, volume: 0.14, onde: 0.25 });
      souffle({ duree: 0.6, volume: 0.18, frequence: 5000, filtre: "highpass" });
    }),
    lancer: effet(() => souffle({ duree: 0.35, volume: 0.12, frequence: 2500, filtre: "bandpass" })),
    envoi: effet(() => {
      souffle({ duree: 0.1, volume: 0.25, frequence: 6000, filtre: "highpass" });
      ton({ f: 400, f2: 1600, duree: 0.15, volume: 0.15, onde: 0.25 });
      ton({ f: 1600, debut: 0.15, duree: 0.12, volume: 0.1, onde: 0.125 });
    }),
    rappel: effet(() => ton({ f: 1600, f2: 300, duree: 0.3, volume: 0.13, onde: 0.25 })),
    attaque: effet((type, categorie) => {
      if (categorie === "physical") {
        souffle({ duree: 0.18, volume: 0.18, frequence: 2500, filtre: "bandpass" });
        return;
      }
      (SPECIALES[type] || (() => ton({ f: 900, f2: 200, duree: 0.3, volume: 0.13, onde: 0.25 })))();
    }),
    coup: effet((multiplicateur, critique) => {
      const faible = multiplicateur < 1;
      souffle({ duree: faible ? 0.12 : 0.2, volume: faible ? 0.25 : 0.5, frequence: faible ? 700 : 2200 });
      ton({ f: faible ? 160 : 220, f2: 50, duree: 0.18, volume: faible ? 0.2 : 0.32, onde: 0.5 });
      if (multiplicateur > 1) {
        souffle({ debut: 0.09, duree: 0.2, volume: 0.45, frequence: 3000 });
        ton({ f: 300, f2: 60, debut: 0.09, duree: 0.2, volume: 0.28 });
      }
      if (critique) ton({ f: 2000, f2: 1000, duree: 0.08, volume: 0.14, onde: 0.125 });
    }),
    ko: effet(() => {
      ton({ f: 700, f2: 60, duree: 0.9, volume: 0.2, onde: 0.5 });
      souffle({ debut: 0.2, duree: 0.6, volume: 0.12, frequence: 500 });
    }),
    alerte: effet(() => {
      for (let i = 0; i < 3; i++) {
        ton({ f: 988, debut: i * 0.28, duree: 0.1, volume: 0.1, onde: 0.5 });
        ton({ f: 784, debut: i * 0.28 + 0.12, duree: 0.1, volume: 0.1, onde: 0.5 });
      }
    }),
    victoire: effet(() => melodie(
      [[0, 72], [1, 76], [2, 79], [3, 84], [5, 79], [6, 84], [8, 88, 6]],
      [[0, 48, 3], [3, 55, 2], [5, 52, 2], [8, 48, 6]],
    )),
    defaite: effet(() => melodie(
      [[0, 69, 2], [2, 65, 2], [4, 62, 2], [6, 57, 6]],
      [[0, 45, 8]],
    )),
    cri(id, grave = false) {
      if (!etat.effets || !id) return;
      const audio = new Audio(CRI(id));
      audio.volume = 0.3;
      if (grave) {
        audio.preservesPitch = false;
        audio.playbackRate = 0.8;
      }
      audio.play().catch(() => {});
    },
  };
})();
