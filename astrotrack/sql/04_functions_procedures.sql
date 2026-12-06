-- 04_functions_procedures.sql

-- 1. Fonction SQL : Note globale pondérée
CREATE OR REPLACE FUNCTION public.fn_note_globale_compte(p_id_utilisateur INT)
RETURNS NUMERIC(5, 2)
LANGUAGE plpgsql
STABLE
SECURITY INVOKER
AS $$
DECLARE
    v_moyenne_recue NUMERIC(5, 2);
    v_nb_validees INT;
    v_nb_rejetees INT;
    v_nb_evals INT;
    v_taux_succes NUMERIC(5, 2);
    v_note_globale NUMERIC(5, 2);
BEGIN
    SELECT
        ROUND(AVG(e.note), 2)
    INTO v_moyenne_recue
    FROM public.observation o
    JOIN public.evalue e ON e.id_observation = o.id_observation
    WHERE o.id_utilisateur = p_id_utilisateur
      AND o.statut_validation <> 'BROUILLON';

    SELECT
        COUNT(*) FILTER (WHERE statut_validation = 'VALIDEE'),
        COUNT(*) FILTER (WHERE statut_validation = 'REJETEE')
    INTO v_nb_validees, v_nb_rejetees
    FROM public.observation
    WHERE id_utilisateur = p_id_utilisateur;

    SELECT COUNT(*)
    INTO v_nb_evals
    FROM public.evalue
    WHERE id_utilisateur = p_id_utilisateur;

    IF (v_nb_validees + v_nb_rejetees) > 0 THEN
        v_taux_succes := (v_nb_validees::NUMERIC / (v_nb_validees + v_nb_rejetees)) * 100.0;
    ELSE
        v_taux_succes := NULL;
    END IF;

    IF v_moyenne_recue IS NULL AND v_taux_succes IS NULL THEN
        -- Cas d'un chercheur sans observations propres : score basé sur sa participation
        IF v_nb_evals > 0 THEN
            RETURN LEAST(100.00, ROUND(70.00 + LEAST(v_nb_evals * 1.5, 30.00), 2));
        END IF;
        RETURN 0.00;
    ELSIF v_moyenne_recue IS NOT NULL AND v_taux_succes IS NOT NULL THEN
        v_note_globale := ROUND((v_moyenne_recue * 0.70) + (v_taux_succes * 0.30), 2);
    ELSE
        v_note_globale := COALESCE(v_moyenne_recue, v_taux_succes, 0.00);
    END IF;

    RETURN LEAST(100.00, GREATEST(0.00, v_note_globale));
END;
$$;

-- 2. Fonction SQL : Score de réputation d'un utilisateur
CREATE OR REPLACE FUNCTION public.fn_score_reputation(p_id_utilisateur INT)
RETURNS INT
LANGUAGE sql
STABLE
SECURITY INVOKER
AS $$
    SELECT COALESCE(
        (SELECT score_reputation FROM public.mv_stats_utilisateurs WHERE id_utilisateur = p_id_utilisateur),
        0
    );
$$;

-- 3. Procédure : Rafraîchissement des vues matérialisées
CREATE OR REPLACE PROCEDURE public.sp_rafraichir_vues_stats()
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    REFRESH MATERIALIZED VIEW public.mv_stats_utilisateurs;
    REFRESH MATERIALIZED VIEW public.mv_stats_objets;
END;
$$;

-- 4. Procédure : Soumission d'un brouillon + Ping des chercheurs du domaine concerné
CREATE OR REPLACE PROCEDURE public.sp_soumettre_observation(p_id_observation INT)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
DECLARE
    v_current_user_id INT;
    v_current_role TEXT;
    v_obs RECORD;
    v_nb_notifies INT := 0;
BEGIN
    v_current_user_id := NULLIF(current_setting('app.current_user_id', true), '')::INT;
    v_current_role := COALESCE(NULLIF(current_setting('role', true), 'none'), current_user);

    SELECT
        o.id_observation,
        o.id_utilisateur,
        o.statut_validation,
        o.titre,
        c.code_catalogue,
        c.id_categorie,
        cat.nom_categorie
    INTO v_obs
    FROM public.observation o
    JOIN public.corps_celeste c ON c.id_corps = o.id_corps
    JOIN public.categorie cat ON cat.id_categorie = c.id_categorie
    WHERE o.id_observation = p_id_observation
    FOR UPDATE OF o;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Observation #% introuvable', p_id_observation
            USING ERRCODE = 'P0002';
    END IF;

    IF v_current_role <> 'app_admin'
       AND (v_current_user_id IS NULL OR v_obs.id_utilisateur <> v_current_user_id) THEN
        RAISE EXCEPTION 'Accès refusé : Vous ne pouvez soumettre que vos propres brouillons'
            USING ERRCODE = '42501';
    END IF;

    IF v_obs.statut_validation <> 'BROUILLON' THEN
        RAISE EXCEPTION 'Soumission impossible : l''observation est déjà au statut %.', v_obs.statut_validation
            USING ERRCODE = 'P0001';
    END IF;

    UPDATE public.observation
    SET statut_validation = 'SOUMISE'
    WHERE id_observation = p_id_observation;

    -- Ping automatique de tous les chercheurs experts du domaine concerné 
    INSERT INTO public.notification (id_destinataire, id_observation, message)
    SELECT
        u.id_utilisateur,
        p_id_observation,
        format(
            'Nouvelle observation à évaluer dans votre domaine (%s) : %s — %s',
            v_obs.nom_categorie,
            v_obs.code_catalogue,
            v_obs.titre
        )
    FROM public.utilisateur u
    WHERE u.role = 'CHERCHEUR'
      AND u.domaine_categorie_id = v_obs.id_categorie
      AND u.id_utilisateur <> v_obs.id_utilisateur;

    GET DIAGNOSTICS v_nb_notifies = ROW_COUNT;

    -- Si aucun chercheur n'est spécialisé sur cette catégorie alors on notifie tous les chercheurs
    IF v_nb_notifies = 0 THEN
        INSERT INTO public.notification (id_destinataire, id_observation, message)
        SELECT
            u.id_utilisateur,
            p_id_observation,
            format(
                'Nouvelle observation soumise (%s) : %s — %s',
                v_obs.nom_categorie,
                v_obs.code_catalogue,
                v_obs.titre
            )
        FROM public.utilisateur u
        WHERE u.role = 'CHERCHEUR'
          AND u.id_utilisateur <> v_obs.id_utilisateur;
    END IF;
END;
$$;


-- 5. Procédure : Certification finale
CREATE OR REPLACE PROCEDURE public.sp_certifier_observation(
    p_id_observation INT,
    p_decision VARCHAR
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
DECLARE
    v_current_user_id INT;
    v_current_role TEXT;
    v_obs RECORD;
    v_nb_evals INT;
    v_moyenne NUMERIC(5, 2);
BEGIN
    v_current_user_id := NULLIF(current_setting('app.current_user_id', true), '')::INT;
    v_current_role := COALESCE(NULLIF(current_setting('role', true), 'none'), current_user);

    IF v_current_role NOT IN ('app_chercheur', 'app_admin', 'astro_owner', 'postgres') THEN
        RAISE EXCEPTION 'Erreur : Juste les chercheurs peuvent certifier une observation'
            USING ERRCODE = '42501';
    END IF;

    SELECT id_observation, id_utilisateur, statut_validation, titre
    INTO v_obs
    FROM public.observation
    WHERE id_observation = p_id_observation
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Observation #% introuvable', p_id_observation
            USING ERRCODE = 'P0002';
    END IF;

    IF v_current_role <> 'app_admin'
       AND v_current_user_id IS NOT NULL
       AND v_obs.id_utilisateur = v_current_user_id THEN
        RAISE EXCEPTION 'Erreur règle métier : Auto-évaluation interdite'
            USING ERRCODE = '42501';
    END IF;

    IF v_obs.statut_validation <> 'SOUMISE' THEN
        RAISE EXCEPTION 'Certification impossible : l''observation n''est pas au statut SOUMISE (statut actuel : %)', v_obs.statut_validation
            USING ERRCODE = 'P0001';
    END IF;

    IF p_decision NOT IN ('VALIDEE', 'REJETEE') THEN
        RAISE EXCEPTION 'Décision invalide : la certification doit être VALIDEE ou REJETEE'
            USING ERRCODE = 'P0001';
    END IF;

    IF p_decision = 'VALIDEE' THEN
        SELECT COUNT(*)::INT, ROUND(AVG(note), 1)
        INTO v_nb_evals, v_moyenne
        FROM public.evalue
        WHERE id_observation = p_id_observation;

        IF v_nb_evals < 2 THEN
            RAISE EXCEPTION 'Erreur règle métier : Certification impossible - au moins 2 évaluations sont requises (actuellement %/2).', v_nb_evals
                USING ERRCODE = 'P0001';
        END IF;

        IF v_moyenne < 70.0 THEN
            RAISE EXCEPTION 'Erreur règle métier : Certification impossible - la moyenne doit être >= 70/100 (moyenne actuelle : %/100).', v_moyenne
                USING ERRCODE = 'P0001';
        END IF;
    END IF;

    UPDATE public.observation
    SET statut_validation = p_decision
    WHERE id_observation = p_id_observation;

    INSERT INTO public.notification (id_destinataire, id_observation, message)
    VALUES (
        v_obs.id_utilisateur,
        p_id_observation,
        format('Votre observation "%s" a été certifiée : %s.', v_obs.titre, p_decision)
    );
END;
$$;
