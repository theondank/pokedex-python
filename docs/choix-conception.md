## Choix de la base de données : 

 - PostgreSQL : ce choix nous permet de gérer un volume de données important tout en conservant une grande flexibilité dans l'utilisation de la base.

## Choix de la stratégie d'import :

- Les données sont importées une seule fois depuis PokéAPI avec deux commandes : `import_types` puis `import_pokemon`.
- Pas besoin d'être connecté 
- La recherche, le filtre par type et le tri se font directement en SQL.


## Choix de la librairie et de la palette de couleurs : 
- Bootsrap 5 en tant que librairie du projet, permet de réutiliser des composants prêt à l'emploi et les personnaliser

- Chaque type de pokémon à sa palette de couleur associé (3 Couleurs), le but est de faire un rappel a ce type dans l'UI sélectionné :

| Type | Forte (`--type-main`) | Claire (`--type-light`) | Accent (`--type-accent`) |
|---|---|---|---|
| Normal | ![](swatches/a4624a.svg) `#a4624a` | ![](swatches/f6e6bd.svg) `#f6e6bd` | ![](swatches/315a7b.svg) `#315a7b` |
| Feu | ![](swatches/de0000.svg) `#de0000` | ![](swatches/ffeecd.svg) `#ffeecd` | ![](swatches/ff834a.svg) `#ff834a` |
| Eau | ![](swatches/224a6d.svg) `#224a6d` | ![](swatches/d7eef5.svg) `#d7eef5` | ![](swatches/7b7bb4.svg) `#7b7bb4` |
| Électrik | ![](swatches/f6ac29.svg) `#f6ac29` | ![](swatches/ffeed5.svg) `#ffeed5` | ![](swatches/edce5e.svg) `#edce5e` |
| Plante | ![](swatches/73ac31.svg) `#73ac31` | ![](swatches/8fdf72.svg) `#8fdf72` | ![](swatches/3a7a53.svg) `#3a7a53` |
| Glace | ![](swatches/41a4e6.svg) `#41a4e6` | ![](swatches/e8e8e8.svg) `#e8e8e8` | ![](swatches/904fba.svg) `#904fba` |
| Combat | ![](swatches/9c6a6a.svg) `#9c6a6a` | ![](swatches/ffe6b4.svg) `#ffe6b4` | ![](swatches/869c90.svg) `#869c90` |
| Poison | ![](swatches/62416a.svg) `#62416a` | ![](swatches/e69cd5.svg) `#e69cd5` | ![](swatches/d84633.svg) `#d84633` |
| Sol | ![](swatches/4a3910.svg) `#4a3910` | ![](swatches/ffffff.svg) `#ffffff` | ![](swatches/f6d520.svg) `#f6d520` |
| Vol | ![](swatches/cd6ab4.svg) `#cd6ab4` | ![](swatches/72bccc.svg) `#72bccc` | ![](swatches/252531.svg) `#252531` |
| Psy | ![](swatches/6a319c.svg) `#6a319c` | ![](swatches/ded5e6.svg) `#ded5e6` | ![](swatches/837b9c.svg) `#837b9c` |
| Insecte | ![](swatches/6ad531.svg) `#6ad531` | ![](swatches/eeeeff.svg) `#eeeeff` | ![](swatches/455f4a.svg) `#455f4a` |
| Roche | ![](swatches/8b7341.svg) `#8b7341` | ![](swatches/b4b49c.svg) `#b4b49c` | ![](swatches/413931.svg) `#413931` |
| Spectre | ![](swatches/5a4a9c.svg) `#5a4a9c` | ![](swatches/d5accd.svg) `#d5accd` | ![](swatches/de5239.svg) `#de5239` |
| Dragon | ![](swatches/7383d5.svg) `#7383d5` | ![](swatches/ded5de.svg) `#ded5de` | ![](swatches/ee9c39.svg) `#ee9c39` |
| Ténèbres | ![](swatches/29314a.svg) `#29314a` | ![](swatches/a49cac.svg) `#a49cac` | ![](swatches/ddcc7a.svg) `#ddcc7a` |
| Acier | ![](swatches/7b94a4.svg) `#7b94a4` | ![](swatches/deeeff.svg) `#deeeff` | ![](swatches/393951.svg) `#393951` |
| Fée | ![](swatches/ee6a7b.svg) `#ee6a7b` | ![](swatches/ffd5bd.svg) `#ffd5bd` | ![](swatches/78ace3.svg) `#78ace3` |

## Modèle de données :

- `Pokemon` contient les informations d'un Pokémon : noms, taille, poids, 6 statistiques, images et description.
- Un Pokémon a 1 ou 2 types, plusieurs talents et plusieurs attaques.
- `PokemonType` garde l'ordre des types (type principal, type secondaire).
- `PokemonAbility` indique si le talent est caché.
- Ces deux tables intermédiaires existent parce que la relation porte une information (l'ordre, le talent caché).
- `TypeEffectiveness` stocke le multiplicateur de dégâts d'un type attaquant sur un type défenseur. Une paire absente vaut ×1.
- Une équipe (`Team`) contient jusqu'à 5 Pokémon (`TeamMember`), chacun à une position unique, sans doublon.


## Règles de combat :

- Deux équipes de 5 Pokémon s'affrontent au tour par tour.
- À chaque tour, chaque camp attaque ou change de Pokémon. Le Pokémon le plus rapide agit en premier.
- Seules leurs statistiques de base font la différence.
- Les dégâts suivent la formule officielle simplifiée : puissance, attaque, défense, bonus de même type, multiplicateur de type, part de hasard et coup critique.
- Une attaque est physique ou spéciale selon son type, car notre modèle ne stocke pas cette information.
- Le moteur (`battle/engine.py`) est écrit en Python.
- L'état du combat est gardé dans la session, car un combat ne dure que le temps d'une partie.


# Choix entre IA et 2 joueurs :

- Les deux modes sont disponibles
- Contre l'IA : on peut jouer seul, avec deux niveaux.
  - Novice : attaque au hasard et change parfois de Pokémon.
  - Stratège : choisit l'attaque qui fait le plus de dégâts et change de Pokémon s'il est très désavantagé.
- À deux sur le même écran : le joueur 1 choisit, puis le joueur 2, et le tour se résout.
- Le moteur attend deux choix par tour, peu importe qui les fait.





 
