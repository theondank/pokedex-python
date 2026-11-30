# Pokédex Python — EPSI B3

Pokédex web en Django : consultation des Pokémon (données PokéAPI), équipes de 5 et combats.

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

## Commandes utiles

```bash
python manage.py createsuperuser   # créer un compte pour l'admin Django (http://127.0.0.1:8000/admin/)
```

## Contribuer

Méthode de travail de l'équipe (branches, commits, Pull Requests) : voir [CONTRIBUTING.md](CONTRIBUTING.md).
