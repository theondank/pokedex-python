# Pokédex Python — EPSI B3

Pokédex web en Django : consultation des Pokémon (données PokéAPI), équipes de 5 et combats.

- [Installation](#installation) : mettre le projet en route.
- [Utilisation](#utilisation) : guide du site, page par page.

## Prérequis

- Python 3.10 à 3.13 ([télécharger](https://www.python.org/downloads/))
- PostgreSQL 14 ou plus récent ([télécharger](https://www.postgresql.org/download/)) : retenir le mot de passe de l'utilisateur `postgres` et le port choisis à l'installation (5432 par défaut)
- Git
- Une connexion Internet pour l'import des données depuis [PokéAPI](https://pokeapi.co/) (étape 7)

Vérifier les versions installées :

```bash
python --version      # Windows (python3 --version sur macOS / Linux)
git --version
```

## Installation

### 1. Cloner le dépôt

```bash
git clone https://github.com/theondank/pokedex-python.git
cd pokedex-python
```

### 2. Créer et activer l'environnement virtuel

**Windows (PowerShell)**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Si PowerShell refuse d'exécuter le script (« l'exécution de scripts est désactivée »), autoriser les scripts locaux une fois pour toutes, puis relancer l'activation :

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

**Windows (Git Bash)**

```bash
python -m venv .venv
source .venv/Scripts/activate
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Le terminal doit afficher `(.venv)` au début de la ligne. Toutes les commandes suivantes se lancent avec le venv activé.

### 3. Installer les dépendances

```bash
python -m pip install -r requirements.txt
```

### 4. Créer la base de données locale (PostgreSQL)

Ouvrir `psql` avec l'utilisateur `postgres` (il demande son mot de passe) :

**Windows** : remplacer `19` par votre version de PostgreSQL et `5432` par votre port

```powershell
& "C:\Program Files\PostgreSQL\19\bin\psql.exe" -U postgres -p 5432
```

```bash
# Git Bash
"/c/Program Files/PostgreSQL/19/bin/psql" -U postgres -p 5432
```

**macOS / Linux**

```bash
psql -U postgres
```

Puis, dans `psql` :

```sql
CREATE USER pokedex WITH PASSWORD 'pokedex';
ALTER USER pokedex CREATEDB;
CREATE DATABASE pokedex OWNER pokedex;
\q
```

### 5. Configurer la connexion

Copier le fichier modèle :

```bash
cp .env.example .env              # Git Bash, macOS, Linux
Copy-Item .env.example .env       # PowerShell
```

Puis ouvrir `.env` et renseigner le mot de passe (`pokedex` si vous avez gardé celui de l'étape 4) et le port de PostgreSQL :

```
DB_NAME=pokedex
DB_USER=pokedex
DB_PASSWORD=pokedex
DB_HOST=localhost
DB_PORT=5432
```

### 6. Créer les tables

```bash
python manage.py migrate
```

### 7. Importer les données

Deux commandes, à lancer dans cet ordre :

```bash
python manage.py import_types     # 18 types en français et table des faiblesses
python manage.py import_pokemon   # 251 Pokémon (générations 1 et 2) avec talents et attaques
```

L'import des Pokémon interroge PokéAPI et prend quelques minutes. Pour un essai rapide, limiter le nombre de Pokémon :

```bash
python manage.py import_pokemon --limit 20
```

Les deux commandes peuvent être relancées sans créer de doublon (par exemple après une coupure réseau).

### 8. Lancer le serveur

```bash
python manage.py runserver
```

Ouvrir http://127.0.0.1:8000 dans le navigateur.

Arrêter le serveur avec `Ctrl + C`. Pour les lancements suivants, il suffit de réactiver le venv (étape 2) puis de relancer `runserver` : les données restent en base.

## Utilisation

Le site a trois rubriques, toujours accessibles dans la barre du haut : **Pokédex**, **Équipes** et **Combat**. La barre de recherche est présente sur toutes les pages.

### 1. Parcourir le Pokédex

![Liste des Pokémon avec les filtres par type](docs/captures/1-pokedex.png)

- La page d'accueil affiche les 251 Pokémon, 24 par page. Les boutons en bas de page changent de page.
- **Filtrer par type** : cliquer sur un type (Feu, Eau…). « Tous » retire le filtre.
- **Trier** : choisir un ordre dans « Trier par » (numéro, nom, stat totale), puis cliquer sur « Trier ».
- **Rechercher** : taper un nom ou un numéro dans la barre du haut.
  - Des suggestions apparaissent pendant la saisie. Les flèches haut et bas les parcourent, Entrée ouvre la fiche, Échap ferme la liste.
  - Le nom anglais marche aussi (« charizard » trouve Dracaufeu).
  - S'il n'y a qu'un seul résultat, la fiche s'ouvre directement.
- La recherche, le filtre et le tri se combinent.

### 2. Consulter une fiche

![Fiche de Dracaufeu](docs/captures/2-fiche.png)

- Cliquer sur une carte ouvre la fiche du Pokémon.
- **Normal / Shiny**, sous l'image, affiche la version chromatique.
- Les boutons **N° 005** et **N° 007** passent au Pokémon précédent ou suivant. **← Retour au Pokédex** revient à la liste.
- La fiche présente :
  - l'**étiquette** : taille, poids, talents, origine ;
  - le **gabarit** : la taille comparée à un humain de 1,70 m ;
  - les **statistiques de base**, comparées à la moyenne des 251 Pokémon ;
  - les **sensibilités aux types** : les attaques qui lui font ×4, ×2, ×½, ×¼ ou aucun dégât.
- **Ajouter à l'équipe** : choisir une équipe dans la liste, puis cliquer sur le bouton. Les équipes complètes ou qui ont déjà ce Pokémon ne sont pas proposées.

### 3. Composer ses équipes

![Page des équipes](docs/captures/3-equipes.png)

Règles d'une équipe :

- 5 Pokémon au maximum ;
- pas deux fois le même Pokémon.

Actions :

- **Nouvelle équipe** : donner un nom, puis ajouter des Pokémon.
- **Équipe aléatoire** : crée une équipe complète de 5 Pokémon tirés au hasard.
- **Modifier** ouvre l'éditeur de l'équipe :
  - la liste de tous les Pokémon s'affiche ;
  - le champ de recherche la filtre pendant la saisie ;
  - **Ajouter** place le Pokémon dans la première case libre ;
  - **Retirer**, sous un membre, libère sa case ;
  - **Renommer** change le nom de l'équipe.
- **Supprimer** demande une confirmation. Les Pokémon restent dans le Pokédex.

### 4. Lancer un combat

![Préparation d'un combat](docs/captures/4-combat.png)

1. **Choisir l'adversaire** :
   - **Contre l'IA** : niveau **Novice** (joue au hasard) ou **Stratège** (vise les faiblesses et change de Pokémon quand il est en danger) ;
   - **À deux, sur le même écran** : les joueurs choisissent chacun leur tour.
2. **Choisir les équipes** : pour chaque camp, prendre une équipe enregistrée dans la liste « Équipe », ou garder le tirage au hasard. **Nouveau tirage** refait une équipe au hasard. Seules les équipes complètes (5 Pokémon) peuvent combattre.
3. Cliquer sur **Lancer le combat**.

Pendant le combat :

- À chaque tour, choisir une **attaque** ou **Changer de Pokémon**.
- Les changements passent en premier, puis le Pokémon le plus rapide attaque.
- L'efficacité de chaque attaque est indiquée (×2, ×½, ×0…) et le journal raconte le tour.
- Quand un Pokémon est K.O., on choisit celui qui le remplace.
- Le premier camp qui n'a plus de Pokémon perd. **Abandonner** met fin au combat tout de suite.
- À la fin, **Rejouer** relance avec les mêmes équipes, **Nouveau combat** revient à la préparation.

Règles détaillées du combat : [docs/combat.md](docs/combat.md).


## Contribuer

Méthode de travail de l'équipe (branches, commits, Pull Requests) : voir [CONTRIBUTING.md](CONTRIBUTING.md).
