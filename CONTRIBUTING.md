# Travailler sur le projet

Règle d'or : **un ticket = une branche = une Pull Request**. Personne ne pousse directement sur `main`.

- Tickets et tableau de suivi : [GitHub Project](https://github.com/users/theondank/projects/9)
- Échéance : lundi 30/11 à 12h30. On fait tous les **P0** avant de toucher aux P1 et P2.

---

## 1. Première installation (une seule fois)

### 1.1 Cloner et installer

Suivre les étapes 1 à 3 du [README](README.md) : clone, environnement virtuel, `pip install`.

### 1.2 Créer sa base PostgreSQL

Chacun a sa propre base, sur sa machine. Ouvrir `psql` avec l'utilisateur `postgres` (mot de passe choisi à l'installation de PostgreSQL) :

```bash
# Windows (Git Bash) — remplacer 19 par votre version et 5432 par votre port
"/c/Program Files/PostgreSQL/19/bin/psql" -U postgres -p 5432

# macOS / Linux
psql -U postgres
```

Puis, dans `psql` :

```sql
CREATE USER pokedex WITH PASSWORD 'pokedex';
ALTER USER pokedex CREATEDB;
CREATE DATABASE pokedex OWNER pokedex;
\q
```

`CREATEDB` est nécessaire pour que `python manage.py test` puisse créer sa base de test.

### 1.3 Créer son fichier `.env`

```bash
cp .env.example .env
```

Puis adapter `.env` à sa machine, en particulier `DB_PORT` (5432 par défaut) et `DB_PASSWORD`. Ce fichier n'est **jamais** commité : il est dans le `.gitignore`.

### 1.4 Vérifier

```bash
python manage.py migrate
python manage.py runserver
```

http://127.0.0.1:8000 doit s'afficher.

---

## 2. Traiter un ticket, pas à pas

Exemple avec le ticket **DATA-1 (#6)**.

### 2.1 Prendre le ticket

1. Dans le [Project](https://github.com/users/theondank/projects/9), choisir un ticket de son lot dont les dépendances (« Dépend de » dans l'issue) sont terminées.
2. S'assigner l'issue : bouton **Assignees** dans l'issue, ou `gh issue edit 6 --add-assignee @me`.
3. Passer la carte en **En cours**.

### 2.2 Partir d'un `main` à jour

```bash
git switch main
git pull
```

### 2.3 Créer la branche du ticket

```bash
git switch -c feat/DATA-1
```

| Préfixe | Quand |
|---|---|
| `feat/<TICKET>` | Un ticket du backlog (cas normal) |
| `fix/<TICKET>` ou `fix/<sujet-court>` | Correction d'un bug déjà mergé |
| `docs/<sujet-court>` | Documentation seule |

### 2.4 Coder et committer

Faire des petits commits, au format [Conventional Commits](https://www.conventionalcommits.org/fr/) :

```bash
git add pokedex/models.py
git commit -m "feat: ajouter les modèles Pokemon et Type"
```

| Type | Pour |
|---|---|
| `feat:` | Nouvelle fonctionnalité |
| `fix:` | Correction de bug |
| `docs:` | Documentation |
| `style:` | CSS, mise en forme (pas de changement de logique) |
| `refactor:` | Réorganisation du code sans changer le comportement |
| `test:` | Tests |
| `chore:` | Configuration, dépendances, outillage |

Cas particuliers :

- **Nouvelle dépendance** : `python -m pip install <paquet>` puis `python -m pip freeze > requirements.txt`, et committer `requirements.txt`.
- **Modification d'un modèle** : `python manage.py makemigrations`, puis committer le fichier créé dans `migrations/`. Ne jamais modifier une migration déjà mergée dans `main` : en créer une nouvelle.

### 2.5 Récupérer les derniers changements de `main` avant la PR

```bash
git fetch origin
git merge origin/main
```

En cas de conflit, voir la section 4. Ensuite, vérifier que tout marche encore :

```bash
python manage.py migrate
python manage.py check
python manage.py test
python manage.py runserver   # tester la fonctionnalité à la main
```

### 2.6 Pousser et ouvrir la Pull Request

```bash
git push -u origin feat/DATA-1
gh pr create --title "DATA-1 · Modéliser les données Pokémon" --body "Closes #6"
```

On peut aussi ouvrir la PR depuis GitHub (bouton **Compare & pull request**). Le modèle de description se remplit tout seul.

- Titre : `<TICKET> · <titre de l'issue>`.
- Description : `Closes #<numéro>` pour que l'issue se ferme automatiquement au merge.
- Passer la carte en **En revue (PR)** et prévenir le groupe.

### 2.7 Relecture

Un **autre membre** relit la PR :

1. Onglet **Files changed** : lire le code et commenter les lignes si besoin.
2. Récupérer la branche pour tester :
   ```bash
   git fetch origin
   git switch feat/DATA-1
   python manage.py migrate
   python manage.py runserver
   ```
3. Vérifier les critères d'acceptation de l'issue.
4. **Review changes** → **Approve**, ou **Request changes** avec ce qui manque.

L'auteur corrige en poussant de nouveaux commits sur la même branche : la PR se met à jour toute seule.

### 2.8 Merger

Une fois la PR approuvée, l'auteur clique sur **Squash and merge** (un seul commit propre dans `main`), puis **Delete branch**. La carte passe en **Terminé**.

### 2.9 Après chaque merge (tout le monde)

```bash
git switch main
git pull
python -m pip install -r requirements.txt   # si requirements.txt a changé
python manage.py migrate                    # si de nouvelles migrations sont arrivées
git branch -d feat/DATA-1                   # supprimer sa branche locale terminée
```

---

## 3. Qui touche quels fichiers

Pour limiter les conflits, chaque lot travaille surtout dans ses propres fichiers :

| Lot | Responsable de |
|---|---|
| A — Données | `pokedex/models.py`, `pokedex/management/commands/`, `pokedex/fixtures/` |
| B — Interface | `pokedex/templates/`, `pokedex/static/`, `pokedex/views.py` |
| C — Équipes & combat | tout le dossier `battle/` |

Fichiers partagés (`pokedex_project/settings.py`, `pokedex_project/urls.py`, `requirements.txt`) : faire des modifications courtes, et ouvrir la PR vite pour que les autres les récupèrent.

---

## 4. Résoudre un conflit

Après `git merge origin/main`, Git indique les fichiers en conflit. Dans chaque fichier :

```
<<<<<<< HEAD
votre version
=======
la version de main
>>>>>>> origin/main
```

1. Garder le bon code (souvent un mélange des deux) et supprimer les trois lignes de marqueurs. VS Code propose des boutons **Accept Current / Incoming / Both**.
2. `git add <fichier>` pour chaque fichier résolu.
3. `git commit` pour terminer le merge.
4. Relancer `python manage.py check` et tester.

Conflit dans un fichier de `migrations/` : ne pas le résoudre à la main, demander au groupe.

---

## 5. À ne jamais faire

- Pousser directement sur `main`.
- Committer `.env`, `.venv/` ou `db.sqlite3`.
- Faire `git push --force` sur une branche qu'un autre membre utilise.
- Merger sa propre PR sans relecture.
- Modifier une migration déjà mergée.

---

## Mémo

| Je veux… | Commande |
|---|---|
| Activer le venv (Git Bash) | `source .venv/Scripts/activate` |
| Mettre `main` à jour | `git switch main && git pull` |
| Commencer un ticket | `git switch -c feat/<TICKET>` |
| Voir mes modifications | `git status` puis `git diff` |
| Récupérer `main` dans ma branche | `git fetch origin && git merge origin/main` |
| Pousser ma branche | `git push -u origin feat/<TICKET>` |
| Ouvrir la PR | `gh pr create --title "<TICKET> · …" --body "Closes #<n>"` |
| Voir les PR à relire | `gh pr list` |
