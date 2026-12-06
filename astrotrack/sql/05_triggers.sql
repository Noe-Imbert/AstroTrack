-- 05_triggers.sql

-- 1. Trigger BEFORE INSERT OR UPDATE ON evalue (FOR EACH ROW)

CREATE OR REPLACE FUNCTION public.fn_trg_check_evaluation_rules()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
DECLARE
    v_obs_auteur_id INT;
    v_obs_statut VARCHAR(20);
    v_eval_role VARCHAR(20);
BEGIN
    SELECT id_utilisateur, statut_validation
    INTO v_obs_auteur_id, v_obs_statut
    FROM public.observation
    WHERE id_observation = NEW.id_observation;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Observation #% introuvable.', NEW.id_observation
            USING ERRCODE = 'P0002';
    END IF;

    -- Règle métier 1: Interdiction d'auto-évaluation
    IF v_obs_auteur_id = NEW.id_utilisateur THEN
        RAISE EXCEPTION 'Erreur règle métier : Auto-évaluation interdite'
            USING ERRCODE = '42501';
    END IF;

    -- Vérification du rôle de celui qui évalue
    SELECT role INTO v_eval_role
    FROM public.utilisateur
    WHERE id_utilisateur = NEW.id_utilisateur;

    IF v_eval_role NOT IN ('CHERCHEUR', 'ADMIN') THEN
        RAISE EXCEPTION 'Erreur règle métier : Seuls les chercheurs peuvent évaluer une observation.'
            USING ERRCODE = '42501';
    END IF;

    -- Une nouvelle évaluation ne peut être que sur une observation SOUMISE
    IF v_obs_statut <> 'SOUMISE' AND current_user NOT IN ('postgres', 'astro_owner') THEN
        RAISE EXCEPTION 'Évaluation impossible : l''observation doit être au statut SOUMISE (statut actuel : %).', v_obs_statut
            USING ERRCODE = 'P0001';
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_check_evaluation_rules ON public.evalue;
CREATE TRIGGER trg_check_evaluation_rules
    BEFORE INSERT OR UPDATE ON public.evalue
    FOR EACH ROW
    EXECUTE FUNCTION public.fn_trg_check_evaluation_rules();

-- 2. Trigger BEFORE DELETE ON observation (FOR EACH ROW)
CREATE OR REPLACE FUNCTION public.fn_trg_protect_locked_observation()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF OLD.statut_validation <> 'BROUILLON'
       AND current_user NOT IN ('app_admin', 'astro_owner', 'postgres') THEN
        RAISE EXCEPTION 'Suppression impossible : seule une observation au statut BROUILLON peut être supprimée.'
        USING ERRCODE = 'P0001';
    END IF;
    RETURN OLD;
END;
$$;

DROP TRIGGER IF EXISTS trg_protect_locked_observation ON public.observation;
CREATE TRIGGER trg_protect_locked_observation
    BEFORE DELETE ON public.observation
    FOR EACH ROW
    EXECUTE FUNCTION public.fn_trg_protect_locked_observation();

-- 3. Triggers AFTER INSERT/UPDATE/DELETE FOR EACH STATEMENT
CREATE OR REPLACE FUNCTION public.fn_trg_refresh_stats_mv()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    REFRESH MATERIALIZED VIEW public.mv_stats_utilisateurs;
    REFRESH MATERIALIZED VIEW public.mv_stats_objets;
    RETURN NULL;
END;
$$;

DROP TRIGGER IF EXISTS trg_refresh_mv_on_observation ON public.observation;
CREATE TRIGGER trg_refresh_mv_on_observation
    AFTER INSERT OR UPDATE OR DELETE ON public.observation
    FOR EACH STATEMENT
    EXECUTE FUNCTION public.fn_trg_refresh_stats_mv();

DROP TRIGGER IF EXISTS trg_refresh_mv_on_evalue ON public.evalue;
CREATE TRIGGER trg_refresh_mv_on_evalue
    AFTER INSERT OR UPDATE OR DELETE ON public.evalue
    FOR EACH STATEMENT
    EXECUTE FUNCTION public.fn_trg_refresh_stats_mv();
