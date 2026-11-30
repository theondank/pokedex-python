# Règles du combat

Version brouillon, appliquée par `battle/engine.py` (moteur) et `battle/ai.py` (IA).

## Déroulement

- Deux équipes de 5 Pokémon s'affrontent au tour par tour. Chaque camp a un Pokémon actif.
- À chaque tour, chaque camp choisit une action : **attaquer** (une des attaques du Pokémon actif) ou **changer de Pokémon**.
- Les deux choix sont enregistrés avant la résolution du tour.
- Ordre : les changements de Pokémon passent en premier, puis les attaques, du Pokémon le plus rapide (Vitesse) au plus lent. En cas d'égalité, le hasard tranche.
- Un Pokémon K.O. avant d'agir n'attaque pas.
- Un Pokémon K.O. est remplacé par un Pokémon de l'équipe encore en état de combattre : le joueur le choisit, l'IA le choisit seule.
- L'équipe qui n'a plus de Pokémon en état de combattre perd. Un joueur peut aussi abandonner.

## Pokémon

- Tous les Pokémon sont au **niveau 50**.
- PV = PV de base × 2 × 50 / 100 + 60. Autres stats = stat de base × 2 × 50 / 100 + 5.

## Attaques

- Chaque Pokémon a de 2 à 4 attaques, choisies parmi :
  - ses vraies capacités importées depuis PokéAPI (`Pokemon.moves`), si elles ont une puissance d'au moins 30 ;
  - une attaque du même type que lui pour chacun de ses types, prise dans une table de vraies capacités (`battle/roster.py`, `TYPE_MOVES`) : une version faible si le total de ses stats de base est sous 450, une version forte sinon.
- Les attaques de son type passent en premier, puis les autres, en privilégiant les types différents.
- Catégorie (règle des premières générations, faute de donnée dans le modèle) : les attaques Feu, Eau, Plante, Électrik, Psy, Glace, Dragon, Ténèbres et Fée sont **spéciales** (Atq. Spé. contre Déf. Spé.), les autres **physiques** (Attaque contre Défense).

## Dégâts

```
dégâts = ((2 × 50 / 5 + 2) × puissance × A / D / 50 + 2)
         × 1,5 si l'attaque est du type du lanceur (STAB)
         × multiplicateur de type (produit sur les types du défenseur : ×0, ×¼, ×½, ×1, ×2, ×4)
         × aléa entre 0,85 et 1
         × 1,5 en cas de coup critique (1 chance sur 16)
```

- Le multiplicateur vient de la table `TypeEffectiveness` (DATA-3).
- Une attaque à ×0 n'inflige aucun dégât (« Ça n'affecte pas… »). Sinon, au moins 1 PV.

## Modes de jeu

Les deux modes sont disponibles depuis `/combat/`.

- **Contre l'IA** (recommandé), deux niveaux :
  - **Novice** : une attaque au hasard, et parfois un changement de Pokémon au hasard (1 fois sur 8).
  - **Stratège** : l'attaque aux dégâts estimés les plus élevés (puissance, stats, STAB, multiplicateur de type). Si son Pokémon est très désavantagé (l'adversaire a une attaque à ×2 ou plus et lui-même rien au-dessus de ×1), il le remplace par le membre de l'équipe qui a le meilleur rapport dégâts infligés / dégâts subis. Il ne change pas deux tours de suite.
- **À deux sur le même écran** : le joueur 1 choisit, puis le joueur 2. Le tour se résout une fois les deux choix faits. Un bandeau indique « Au tour du joueur 1 / 2 ».

## Équipes

- Sur `/combat/`, chaque camp choisit une **équipe enregistrée** (page Équipes) ou un **tirage au hasard** de 5 Pokémon parmi les 251.
- Seules les équipes **complètes** (5 Pokémon) sont sélectionnables : les autres apparaissent grisées avec leur nombre de membres.
- La même équipe peut être choisie des deux côtés.
- Si une équipe choisie est modifiée et devient incomplète, ou est supprimée, avant le lancement, le camp repasse en tirage au hasard.

## État et écran

- L'état complet du combat est un dictionnaire JSON (`Battle.to_dict()`), gardé dans la session Django.
- Chaque action renvoie la liste des évènements du tour (envoi, attaque, coup, K.O., fin). L'écran les joue un par un, puis affiche le nouvel état.
- Sans JavaScript, les mêmes formulaires fonctionnent en rechargeant la page.
