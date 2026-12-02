## Choix des tests

- Je me suis principalement concentrée sur une fonctionnalité de la fiche qui permet d'afficher et contextualiser la taille d'un pokémon sélectionné par rapport à un humain de taille moyenne.

- J'ai choisi cette fonctionnalité car elle comportait des incohérences visuelles à la première implémentation.

- Les calculs sont faits côté serveur par la fonction gabarit()`dans [views.py](./pokedex/views.py). C'est elle que je teste principalement.

- Les tests se trouvent dans [tests](./pokedex/tests.py).

## Choix techniques

- J'ai utilisé SimpleTestCase qui interdit l'accès à la base de données pour mes tests unitaires.

## Test

- J'ai d'abord testé un cas normal celui de Pikachu.
- Ensuite les cas limites : les valeurs pile sur les niveau limites du code.

- J'ai ensuite vérifier que les tests détectent bien un bug, on remplace <= 4 par < 4 dans gabarit() : le test « test_limite_4_metres_pas_de_50cm» passe au rouge car le pas devient de 1m au lieu de 50cm.


## Intégration continue

- La pipeline est dans [ci.yml](./.github/workflows/ci.yml). Elle se lance à chaque push et à chaque pull request sur main.

- Je me suis concentré juste sur les tests de l'app pokedex mais j'aurais pu également rajouter un service postgre afin de gérer les tests présents concernant l'app battle.
 
