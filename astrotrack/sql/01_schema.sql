-- 01_schema.sql

-- Nettoyage des objets si déjà existants
DROP MATERIALIZED VIEW IF EXISTS public.mv_stats_utilisateurs CASCADE;
DROP MATERIALIZED VIEW IF EXISTS public.mv_stats_objets CASCADE;
DROP VIEW IF EXISTS public.v_observations_detail CASCADE;
DROP VIEW IF EXISTS public.v_utilisateurs_public CASCADE;

DROP PROCEDURE IF EXISTS public.sp_soumettre_observation(INT) CASCADE;
DROP PROCEDURE IF EXISTS public.sp_certifier_observation(INT, VARCHAR) CASCADE;
DROP PROCEDURE IF EXISTS public.sp_rafraichir_vues_stats() CASCADE;

DROP FUNCTION IF EXISTS public.fn_note_globale_compte(INT) CASCADE;
DROP FUNCTION IF EXISTS public.fn_score_reputation(INT) CASCADE;
DROP FUNCTION IF EXISTS public.fn_trg_check_evaluation_rules() CASCADE;
DROP FUNCTION IF EXISTS public.fn_trg_protect_locked_observation() CASCADE;
DROP FUNCTION IF EXISTS public.fn_trg_refresh_stats_mv() CASCADE;

DROP TABLE IF EXISTS public.notification CASCADE;
DROP TABLE IF EXISTS public.evalue CASCADE;
DROP TABLE IF EXISTS public.observation_equipement CASCADE;
DROP TABLE IF EXISTS public.observation CASCADE;
DROP TABLE IF EXISTS public.corps_celeste CASCADE;
DROP TABLE IF EXISTS public.equipement CASCADE;
DROP TABLE IF EXISTS public.utilisateur CASCADE;
DROP TABLE IF EXISTS public.categorie CASCADE;

-- 1. Table Categorie
CREATE TABLE public.categorie (
    id_categorie INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nom_categorie VARCHAR(50) NOT NULL UNIQUE,
    code_type VARCHAR(20) NOT NULL CHECK (code_type IN ('GALAXIE', 'NEBULEUSE', 'AMAS', 'PLANETE', 'AUTRE')),
    description VARCHAR(255)
);

-- 2. Table Utilisateur
CREATE TABLE public.utilisateur (
    id_utilisateur INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nom VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    mot_de_passe VARCHAR(255) NOT NULL,
    pseudo VARCHAR(50) NOT NULL UNIQUE,
    role VARCHAR(20) NOT NULL CHECK (role IN ('AMATEUR', 'CHERCHEUR', 'ADMIN')),
    affiliation VARCHAR(150) NOT NULL DEFAULT 'Observatoire Indépendant',
    specialite VARCHAR(150) NOT NULL DEFAULT 'Astronomie générale',
    domaine_categorie_id INT REFERENCES public.categorie(id_categorie) ON DELETE SET NULL,
    score_reputation INT NOT NULL DEFAULT 0 CHECK (score_reputation >= 0),
    avatar_initiales VARCHAR(4) NOT NULL CHECK (char_length(trim(avatar_initiales)) >= 1)
);

-- 3. Table Equipement
CREATE TABLE public.equipement (
    id_equipement INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nom_modele VARCHAR(100) NOT NULL UNIQUE,
    type_equipement VARCHAR(60) NOT NULL
);

-- 4. Table Corps_celeste
CREATE TABLE public.corps_celeste (
    id_corps INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code_catalogue VARCHAR(30) NOT NULL UNIQUE,
    nom_commun VARCHAR(100) NOT NULL,
    constellation VARCHAR(80) NOT NULL DEFAULT 'Non renseignée',
    ascension_droite VARCHAR(30) NOT NULL,
    declinaison VARCHAR(30) NOT NULL,
    magnitude_apparente NUMERIC(5, 2) NOT NULL,
    id_categorie INT NOT NULL REFERENCES public.categorie(id_categorie) ON DELETE RESTRICT
);

-- 5. Table Observation
CREATE TABLE public.observation (
    id_observation INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    titre VARCHAR(140) NOT NULL CHECK (char_length(trim(titre)) >= 3),
    date_obs TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    date_creation DATE NOT NULL DEFAULT CURRENT_DATE,
    statut_validation VARCHAR(20) NOT NULL DEFAULT 'BROUILLON'
                         CHECK (statut_validation IN ('BROUILLON', 'SOUMISE', 'VALIDEE', 'REJETEE')),
    chemin_photo VARCHAR(255) NOT NULL DEFAULT '/photos/obs_2_corps_2.jpg',
    ra VARCHAR(40) NOT NULL,
    declinaison VARCHAR(40) NOT NULL,
    temps_exposition_sec INT NOT NULL CHECK (temps_exposition_sec > 0 AND temps_exposition_sec <= 360000),
    indice_bortle INT NOT NULL CHECK (indice_bortle BETWEEN 1 AND 9),
    notes_techniques TEXT NOT NULL DEFAULT '',
    id_utilisateur INT NOT NULL REFERENCES public.utilisateur(id_utilisateur) ON DELETE CASCADE,
    id_corps INT NOT NULL REFERENCES public.corps_celeste(id_corps) ON DELETE RESTRICT
);

-- 6. Table Observation_equipement
CREATE TABLE public.observation_equipement (
    id_observation INT NOT NULL REFERENCES public.observation(id_observation) ON DELETE CASCADE,
    id_equipement INT NOT NULL REFERENCES public.equipement(id_equipement) ON DELETE RESTRICT,
    PRIMARY KEY (id_observation, id_equipement)
);

-- 7. Table Evalue
CREATE TABLE public.evalue (
    id_evaluation INT GENERATED ALWAYS AS IDENTITY UNIQUE,
    id_utilisateur INT NOT NULL REFERENCES public.utilisateur(id_utilisateur) ON DELETE CASCADE,
    id_observation INT NOT NULL REFERENCES public.observation(id_observation) ON DELETE CASCADE,
    note INT NOT NULL CHECK (note BETWEEN 0 AND 100),
    commentaire VARCHAR(1000) NOT NULL CHECK (char_length(trim(commentaire)) >= 5),
    date_eval TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id_utilisateur, id_observation)
);

-- 8. Table Notification
CREATE TABLE public.notification (
    id_notification INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_destinataire INT NOT NULL REFERENCES public.utilisateur(id_utilisateur) ON DELETE CASCADE,
    id_observation INT NOT NULL REFERENCES public.observation(id_observation) ON DELETE CASCADE,
    message VARCHAR(400) NOT NULL,
    est_lue BOOLEAN NOT NULL DEFAULT FALSE,
    date_creation TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- Index
-- Filtre de l'explorateur et de la console chercheur
CREATE INDEX idx_observation_statut_date
    ON public.observation (statut_validation, date_obs DESC);

-- Accélère les règles RLS et la page "Mes Photos"
CREATE INDEX idx_observation_auteur_statut
    ON public.observation (id_utilisateur, statut_validation);

-- Accélère les jointures et stats par corps céleste
CREATE INDEX idx_observation_corps
    ON public.observation (id_corps);

-- Index couvrant pour les moyennes et les certifs
CREATE INDEX idx_evalue_observation
    ON public.evalue (id_observation) INCLUDE (note);

-- Accélère la consultation des notifications non lues par chercheur
CREATE INDEX idx_notification_destinataire
    ON public.notification (id_destinataire, est_lue, date_creation DESC);

-- Index sur la clé étrangère id_categorie
CREATE INDEX idx_corps_celeste_categorie
    ON public.corps_celeste (id_categorie);

CREATE INDEX idx_utilisateur_role_domaine
    ON public.utilisateur (role, domaine_categorie_id);
