# AstroTrack 

AstroTrack est une plateforme qui met en relation des Astronomes Amateurs et des **Chercheurs Scientifiques**.

---

## Architecture du dépôt

```text
.
├── .env.example
├── .gitignore
├── README.md
└── astrotrack/
    ├── sql/
    │   ├── 01_schema.sql
    │   ├── 02_data.sql
    │   ├── 03_views.sql
    │   ├── 04_functions_procedures.sql
    │   ├── 05_triggers.sql
    │   ├── 06_security.sql
    │   ├── 07_tests.sql
    │   └── generate_data.py
    └── Site/
        ├── backend/
        │   ├── app.py
        │   ├── requirements.txt
        │   ├── media/photos/photos.zip
        │   ├── models/
        │   ├── dao/
        │   └── tests/
        └── frontend/
```

---

## 1. Prérequis & Installation

- **PostgreSQL 17** (ou supérieur)
  - Windows : `winget install --id PostgreSQL.PostgreSQL.17 --exact --silent`
  - Linux (Debian/Ubuntu) : `sudo apt update && sudo apt install -y postgresql-17`
  - macOS (Homebrew) : `brew install postgresql@17 && brew services start postgresql@17`
- **Python 3.11+** et `pip`

---

## 2. Création de la base et exécution des scripts SQL (`01` → `07`)

Créez la base `astrotrack` puis exécutez les 7 scripts dans l'ordre :

```bash
psql -U postgres -h 127.0.0.1 -c "CREATE DATABASE astrotrack;"

for f in \
  astrotrack/sql/01_schema.sql \
  astrotrack/sql/02_data.sql \
  astrotrack/sql/03_views.sql \
  astrotrack/sql/04_functions_procedures.sql \
  astrotrack/sql/05_triggers.sql \
  astrotrack/sql/06_security.sql \
  astrotrack/sql/07_tests.sql; do
  psql -U postgres -h 127.0.0.1 -d astrotrack -v ON_ERROR_STOP=1 -f "$f"
done
```

> **Rejouabilité garantie** : `01_schema.sql` réinitialise proprement les objets existants et `06_security.sql` crée les rôles de manière idempotente. La chaîne `01` → `07` peut être rejouée à tout moment sans erreur.

---

## 3. Configuration & Lancement de l'application

### Configuration (`.env`)
L'application se connecte **exclusivement** avec le rôle `astro_app` (`NOINHERIT`), jamais avec `postgres` ni `astro_owner` :

```env
PGHOST=127.0.0.1
PGPORT=5432
PGDATABASE=astrotrack
PGUSER=astro_app
PGPASSWORD=astro_app_dev_pwd
```

### Installation des dépendances & démarrage du serveur

### Médias (photos)
Décompressez l'archive `photos.zip` dans `astrotrack/Site/backend/media/photos/` avant de lancer le serveur :
```bash
unzip astrotrack/Site/backend/media/photos.zip -d astrotrack/Site/backend/media/photos/
```

```bash
python -m pip install -r astrotrack/Site/backend/requirements.txt
python -m uvicorn app:app --app-dir astrotrack/Site/backend --host 127.0.0.1 --port 8000
```

Accès locaux une fois lancé :
- **Application Web** : http://127.0.0.1:8000

### Lancer les tests automatisés (API + PostgreSQL + RLS)
```bash
python -m pytest astrotrack/Site/backend/tests/test_api_postgres.py -v
```

---

## 4. Comptes de test par rôle

L'interface permet de basculer directement d'un profil à l'autre (sélecteur de compte en bas à gauche) pour tester les droits et les politiques RLS en direct :

| ID | Nom | Rôle applicatif | Rôle PostgreSQL | Permissions principales |
|---:|---|---|---|---|
| `1` | **Lucas Moreau** | `AMATEUR` | `app_user` | Publier/modifier/supprimer **ses** brouillons, soumettre (`sp_soumettre_observation`), consulter les observations validées |
| `2` | **Camille Laurent** | `AMATEUR` | `app_user` | Mêmes droits (isolée de Lucas sur ses propres brouillons via RLS) |
| `3` | **Dr. Éléna Vance** | `CHERCHEUR` | `app_chercheur` | Évaluer les observations soumises (auto-évaluation bloquée par trigger `42501`), certifier (`sp_certifier_observation`) |
| `4` | **Pr. Marc Delacroix** | `CHERCHEUR` | `app_chercheur` | Mêmes droits (spécialisé Nébuleuses / HII) |
| `5` | **Dr. Sophie Kergoat** | `CHERCHEUR` | `app_chercheur` | Mêmes droits (spécialisée Planètes / Amas) |
| `6` | **Admin AstroTrack** | `ADMIN` | `app_admin` | Supervision complète (accès tous statuts via RLS) + rafraîchissement manuel des vues matérialisées (`sp_rafraichir_vues_stats`) |

---

## 5. Membres du groupe
- **Ulysse CLOUZEAU**
- **Noé IMBERT**

---
## 6. Mention sur l'utilisation d'outils d'IA

Une assistance par IA a été utilisée pour développer l'interface web (HTML/CSS/JS) et la mise en place des routes FastAPI. La conception de la base de données (MCD/MLD 3FN), les scripts SQL (`01` à `07`), la politique de sécurité (rôles, `NOINHERIT`, RLS) ainsi que les requêtes SQL présentes dans la couche DAO ont été conçus, revus et testés par les membres du groupe.
