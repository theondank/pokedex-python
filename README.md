# Pokédex Python — EPSI B3

Pokédex web en Django : consultation des Pokémon (données PokéAPI), équipes de 5 et combats.

## Prérequis

- Python 3.10 à 3.13
- PostgreSQL 14 ou plus récent ([télécharger](https://www.postgresql.org/download/)) : retenir le mot de passe de l'utilisateur `postgres` et le port choisis à l'installation (5432 par défaut)
- Git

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

### 7. Lancer le serveur

```bash
python manage.py runserver
```

Ouvrir http://127.0.0.1:8000 dans le navigateur.

## Contribuer

Méthode de travail de l'équipe (branches, commits, Pull Requests) : voir [CONTRIBUTING.md](CONTRIBUTING.md).
