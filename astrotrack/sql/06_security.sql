-- 06_security.sql

-- 1. Création idempotente des rôles
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'astro_owner') THEN
        CREATE ROLE astro_owner NOLOGIN;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_user') THEN
        CREATE ROLE app_user NOLOGIN;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_chercheur') THEN
        CREATE ROLE app_chercheur NOLOGIN;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_admin') THEN
        CREATE ROLE app_admin NOLOGIN;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'astro_app') THEN
        CREATE ROLE astro_app LOGIN PASSWORD 'astro_app_dev_pwd' NOINHERIT;
    END IF;
END;
$$;

-- Le compte peut juste basculer avec SET LOCAL ROLE
GRANT app_user, app_chercheur, app_admin TO astro_app;

-- 2. Transfert de propriété de tous les objets vers astro_owner (NOLOGIN)
ALTER TABLE public.categorie OWNER TO astro_owner;
ALTER TABLE public.utilisateur OWNER TO astro_owner;
ALTER TABLE public.equipement OWNER TO astro_owner;
ALTER TABLE public.corps_celeste OWNER TO astro_owner;
ALTER TABLE public.observation OWNER TO astro_owner;
ALTER TABLE public.observation_equipement OWNER TO astro_owner;
ALTER TABLE public.evalue OWNER TO astro_owner;
ALTER TABLE public.notification OWNER TO astro_owner;

ALTER VIEW public.v_utilisateurs_public OWNER TO astro_owner;
ALTER VIEW public.v_observations_detail OWNER TO astro_owner;

ALTER MATERIALIZED VIEW public.mv_stats_utilisateurs OWNER TO astro_owner;
ALTER MATERIALIZED VIEW public.mv_stats_objets OWNER TO astro_owner;

ALTER FUNCTION public.fn_note_globale_compte(INT) OWNER TO astro_owner;
ALTER FUNCTION public.fn_score_reputation(INT) OWNER TO astro_owner;
ALTER FUNCTION public.fn_trg_check_evaluation_rules() OWNER TO astro_owner;
ALTER FUNCTION public.fn_trg_protect_locked_observation() OWNER TO astro_owner;
ALTER FUNCTION public.fn_trg_refresh_stats_mv() OWNER TO astro_owner;

ALTER PROCEDURE public.sp_soumettre_observation(INT) OWNER TO astro_owner;
ALTER PROCEDURE public.sp_certifier_observation(INT, VARCHAR) OWNER TO astro_owner;
ALTER PROCEDURE public.sp_rafraichir_vues_stats() OWNER TO astro_owner;

-- 3. REVOKE ALL FROM PUBLIC
REVOKE ALL ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL PROCEDURES IN SCHEMA public FROM PUBLIC;

-- Droits de base sur le schéma pour le propriétaire la connexion et les 3 rôles
GRANT USAGE ON SCHEMA public TO astro_owner, astro_app, app_user, app_chercheur, app_admin;


-- 4. Matrice des privilèges au moindre privilège
-- Rôle 1 : app_user (Astronome Amateur)
GRANT SELECT ON public.categorie, public.equipement TO app_user;
GRANT SELECT, INSERT ON public.corps_celeste TO app_user;
GRANT USAGE, SELECT ON SEQUENCE public.corps_celeste_id_corps_seq TO app_user;
GRANT SELECT (
    id_utilisateur, nom, email, pseudo, role, affiliation,
    specialite, domaine_categorie_id, score_reputation, avatar_initiales
) ON public.utilisateur TO app_user;
GRANT SELECT ON public.v_utilisateurs_public, public.v_observations_detail TO app_user;
GRANT SELECT ON public.mv_stats_utilisateurs, public.mv_stats_objets TO app_user;

GRANT SELECT, INSERT, UPDATE, DELETE ON public.observation TO app_user;
GRANT SELECT, INSERT, DELETE ON public.observation_equipement TO app_user;
GRANT SELECT ON public.evalue TO app_user;
GRANT SELECT, UPDATE (est_lue) ON public.notification TO app_user;

GRANT USAGE, SELECT ON SEQUENCE public.observation_id_observation_seq TO app_user;
GRANT USAGE, SELECT ON SEQUENCE public.equipement_id_equipement_seq TO app_user;
GRANT INSERT ON public.equipement TO app_user;

GRANT EXECUTE ON FUNCTION public.fn_note_globale_compte(INT) TO app_user;
GRANT EXECUTE ON FUNCTION public.fn_score_reputation(INT) TO app_user;
GRANT EXECUTE ON PROCEDURE public.sp_soumettre_observation(INT) TO app_user;

-- Rôle 2 : app_chercheur (Chercheur Scientifique)
GRANT SELECT ON public.categorie, public.equipement TO app_chercheur;
GRANT SELECT, INSERT ON public.corps_celeste TO app_chercheur;
GRANT USAGE, SELECT ON SEQUENCE public.corps_celeste_id_corps_seq TO app_chercheur;
GRANT SELECT (
    id_utilisateur, nom, email, pseudo, role, affiliation,
    specialite, domaine_categorie_id, score_reputation, avatar_initiales
) ON public.utilisateur TO app_chercheur;
GRANT SELECT ON public.v_utilisateurs_public, public.v_observations_detail TO app_chercheur;
GRANT SELECT ON public.mv_stats_utilisateurs, public.mv_stats_objets TO app_chercheur;

GRANT SELECT, INSERT, UPDATE, DELETE ON public.observation TO app_chercheur;
GRANT SELECT, INSERT, DELETE ON public.observation_equipement TO app_chercheur;
GRANT SELECT, INSERT, UPDATE ON public.evalue TO app_chercheur;
GRANT SELECT, UPDATE (est_lue) ON public.notification TO app_chercheur;

GRANT USAGE, SELECT ON SEQUENCE public.observation_id_observation_seq TO app_chercheur;
GRANT USAGE, SELECT ON SEQUENCE public.evalue_id_evaluation_seq TO app_chercheur;
GRANT USAGE, SELECT ON SEQUENCE public.equipement_id_equipement_seq TO app_chercheur;
GRANT INSERT ON public.equipement TO app_chercheur;

GRANT EXECUTE ON FUNCTION public.fn_note_globale_compte(INT) TO app_chercheur;
GRANT EXECUTE ON FUNCTION public.fn_score_reputation(INT) TO app_chercheur;
GRANT EXECUTE ON PROCEDURE public.sp_soumettre_observation(INT) TO app_chercheur;
GRANT EXECUTE ON PROCEDURE public.sp_certifier_observation(INT, VARCHAR) TO app_chercheur;

-- Rôle 3 : app_admin (Administrateur Plateforme)
GRANT SELECT, INSERT, UPDATE, DELETE ON public.categorie, public.equipement, public.corps_celeste TO app_admin;
GRANT SELECT (
    id_utilisateur, nom, email, pseudo, role, affiliation,
    specialite, domaine_categorie_id, score_reputation, avatar_initiales
) ON public.utilisateur TO app_admin;
GRANT UPDATE (nom, role, affiliation, specialite, domaine_categorie_id, score_reputation) ON public.utilisateur TO app_admin;
GRANT SELECT ON public.v_utilisateurs_public, public.v_observations_detail TO app_admin;
GRANT SELECT ON public.mv_stats_utilisateurs, public.mv_stats_objets TO app_admin;

GRANT SELECT, INSERT, UPDATE, DELETE ON public.observation, public.observation_equipement, public.evalue, public.notification TO app_admin;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO app_admin;

GRANT EXECUTE ON FUNCTION public.fn_note_globale_compte(INT) TO app_admin;
GRANT EXECUTE ON FUNCTION public.fn_score_reputation(INT) TO app_admin;
GRANT EXECUTE ON PROCEDURE public.sp_soumettre_observation(INT) TO app_admin;
GRANT EXECUTE ON PROCEDURE public.sp_certifier_observation(INT, VARCHAR) TO app_admin;
GRANT EXECUTE ON PROCEDURE public.sp_rafraichir_vues_stats() TO app_admin;

-- 5. Row-Level Security activé et forcé
ALTER TABLE public.observation ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.observation FORCE ROW LEVEL SECURITY;

ALTER TABLE public.evalue ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.evalue FORCE ROW LEVEL SECURITY;

ALTER TABLE public.notification ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notification FORCE ROW LEVEL SECURITY;

-- Suppression au cas où ils existent déjà
DROP POLICY IF EXISTS pol_obs_select_user_chercheur ON public.observation;
DROP POLICY IF EXISTS pol_obs_insert_own ON public.observation;
DROP POLICY IF EXISTS pol_obs_update_own_draft ON public.observation;
DROP POLICY IF EXISTS pol_obs_delete_own_draft ON public.observation;
DROP POLICY IF EXISTS pol_obs_all_admin ON public.observation;

-- Règle SELECT (sur app_user et app_chercheur)
CREATE POLICY pol_obs_select_user_chercheur
    ON public.observation
    FOR SELECT
    TO app_user, app_chercheur
    USING (
        statut_validation <> 'BROUILLON'
        OR id_utilisateur = NULLIF(current_setting('app.current_user_id', true), '')::INT
    );

-- Politique INSERT : un utilisateur ne peut insérer que sous son propre id_utilisateur
CREATE POLICY pol_obs_insert_own
    ON public.observation
    FOR INSERT
    TO app_user, app_chercheur
    WITH CHECK (
        id_utilisateur = NULLIF(current_setting('app.current_user_id', true), '')::INT
        AND statut_validation IN ('BROUILLON', 'SOUMISE')
    );

-- Politique UPDATE : uniquement ses propres brouillons
CREATE POLICY pol_obs_update_own_draft
    ON public.observation
    FOR UPDATE
    TO app_user, app_chercheur
    USING (
        id_utilisateur = NULLIF(current_setting('app.current_user_id', true), '')::INT
        AND statut_validation = 'BROUILLON'
    )
    WITH CHECK (
        id_utilisateur = NULLIF(current_setting('app.current_user_id', true), '')::INT
        AND statut_validation IN ('BROUILLON', 'SOUMISE')
    );

-- Politique DELETE : uniquement ses propres brouillons
CREATE POLICY pol_obs_delete_own_draft
    ON public.observation
    FOR DELETE
    TO app_user, app_chercheur
    USING (
        id_utilisateur = NULLIF(current_setting('app.current_user_id', true), '')::INT
        AND statut_validation = 'BROUILLON'
    );

-- Politique Admin & propriétaire SECURITY DEFINER
DROP POLICY IF EXISTS pol_obs_owner_definer ON public.observation;
CREATE POLICY pol_obs_owner_definer
    ON public.observation
    FOR ALL
    TO astro_owner
    USING (TRUE)
    WITH CHECK (TRUE);

CREATE POLICY pol_obs_all_admin
    ON public.observation
    FOR ALL
    TO app_admin
    USING (TRUE)
    WITH CHECK (TRUE);

-- Politiques RLS sur EVALUE
DROP POLICY IF EXISTS pol_eval_select_all ON public.evalue;
DROP POLICY IF EXISTS pol_eval_insert_own ON public.evalue;
DROP POLICY IF EXISTS pol_eval_update_own ON public.evalue;
DROP POLICY IF EXISTS pol_eval_all_admin ON public.evalue;
DROP POLICY IF EXISTS pol_eval_owner_definer ON public.evalue;

CREATE POLICY pol_eval_owner_definer
    ON public.evalue
    FOR ALL
    TO astro_owner
    USING (TRUE)
    WITH CHECK (TRUE);

CREATE POLICY pol_eval_select_all
    ON public.evalue
    FOR SELECT
    TO app_user, app_chercheur
    USING (TRUE);

CREATE POLICY pol_eval_insert_own
    ON public.evalue
    FOR INSERT
    TO app_chercheur
    WITH CHECK (
        id_utilisateur = NULLIF(current_setting('app.current_user_id', true), '')::INT
    );

CREATE POLICY pol_eval_update_own
    ON public.evalue
    FOR UPDATE
    TO app_chercheur
    USING (id_utilisateur = NULLIF(current_setting('app.current_user_id', true), '')::INT)
    WITH CHECK (id_utilisateur = NULLIF(current_setting('app.current_user_id', true), '')::INT);

CREATE POLICY pol_eval_all_admin
    ON public.evalue
    FOR ALL
    TO app_admin
    USING (TRUE)
    WITH CHECK (TRUE);

-- Politiques RLS sur NOTIFICATION
DROP POLICY IF EXISTS pol_notif_own_select ON public.notification;
DROP POLICY IF EXISTS pol_notif_own_update ON public.notification;
DROP POLICY IF EXISTS pol_notif_all_admin ON public.notification;
DROP POLICY IF EXISTS pol_notif_owner_definer ON public.notification;

CREATE POLICY pol_notif_owner_definer
    ON public.notification
    FOR ALL
    TO astro_owner
    USING (TRUE)
    WITH CHECK (TRUE);

CREATE POLICY pol_notif_own_select
    ON public.notification
    FOR SELECT
    TO app_user, app_chercheur
    USING (id_destinataire = NULLIF(current_setting('app.current_user_id', true), '')::INT);

CREATE POLICY pol_notif_own_update
    ON public.notification
    FOR UPDATE
    TO app_user, app_chercheur
    USING (id_destinataire = NULLIF(current_setting('app.current_user_id', true), '')::INT)
    WITH CHECK (id_destinataire = NULLIF(current_setting('app.current_user_id', true), '')::INT);

CREATE POLICY pol_notif_all_admin
    ON public.notification
    FOR ALL
    TO app_admin
    USING (TRUE)
    WITH CHECK (TRUE);
