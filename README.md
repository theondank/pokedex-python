# Pokédex Python — EPSI B3

Pokédex web en Django : consultation des Pokémon (données PokéAPI), équipes de 5 et combats.

## Prérequis

- Python 3.10 à 3.13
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

Le terminal doit afficher `(.venv)` au début de la ligne.

### 3. Installer les dépendances

```bash
python -m pip install -r requirements.txt
```

### 4. Créer la base de données

```bash
python manage.py migrate
```

### 5. Lancer le serveur

```bash
python manage.py runserver
```

Ouvrir http://127.0.0.1:8000 dans le navigateur.
