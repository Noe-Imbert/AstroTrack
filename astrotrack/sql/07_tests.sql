-- 07_tests.sql

-- 1. Vérification des contraintes d'intégrité
DO $$
BEGIN
    BEGIN
        INSERT INTO public.observation (titre, ra, declinaison, temps_exposition_sec, indice_bortle, id_utilisateur, id_corps)
        VALUES ('Test Bortle invalide', '00h', '+00°', 300, 12, 1, 1);
        RAISE EXCEPTION 'ECHEC TEST 1a : Bortle 12 aurait dû être rejeté';
    EXCEPTION WHEN check_violation THEN
        RAISE NOTICE '[OK] TEST 1a : Contrainte CHECK indice_bortle (1..9) respectée';
    END;

    BEGIN
        INSERT INTO public.evalue (id_utilisateur, id_observation, note, commentaire)
        VALUES (4, 4, 150, 'Note hors limites > 100');
        RAISE EXCEPTION 'ECHEC TEST 1b : Note 150 aurait dû être rejetée';
    EXCEPTION WHEN check_violation THEN
        RAISE NOTICE '[OK] TEST 1b : Contrainte CHECK note (0..100) respectée';
    END;
END;
$$;
-
-- 2. Vérification RLS par rôle
DO $$
DECLARE
    v_lucas_sees_own INT;
    v_lucas_sees_camille INT;
    v_camille_sees_own INT;
    v_camille_sees_lucas INT;
    v_admin_sees_both INT;
BEGIN
    -- Contexte Lucas (app_user, id=1)
    SET LOCAL ROLE app_user;
    PERFORM set_config('app.current_user_id', '1', true);

    SELECT COUNT(*) INTO v_lucas_sees_own FROM public.v_observations_detail WHERE id_observation = 7;
    SELECT COUNT(*) INTO v_lucas_sees_camille FROM public.v_observations_detail WHERE id_observation = 8;

    IF v_lucas_sees_own <> 1 OR v_lucas_sees_camille <> 0 THEN
        RAISE EXCEPTION 'ECHEC TEST 2a : RLS Lucas incorrecte (own=%, camille=%)', v_lucas_sees_own, v_lucas_sees_camille;
    END IF;
    RAISE NOTICE '[OK] TEST 2a : RLS app_user (Lucas #1) voit son brouillon #7 et ne voit pas #8';

    -- Contexte Camille (app_user, id=2)
    PERFORM set_config('app.current_user_id', '2', true);
    SELECT COUNT(*) INTO v_camille_sees_own FROM public.v_observations_detail WHERE id_observation = 8;
    SELECT COUNT(*) INTO v_camille_sees_lucas FROM public.v_observations_detail WHERE id_observation = 7;

    IF v_camille_sees_own <> 1 OR v_camille_sees_lucas <> 0 THEN
        RAISE EXCEPTION 'ECHEC TEST 2b : RLS Camille incorrecte (own=%, lucas=%)', v_camille_sees_own, v_camille_sees_lucas;
    END IF;
    RAISE NOTICE '[OK] TEST 2b : RLS app_user (Camille #2) voit son brouillon #8 et ne voit pas #7';

    -- Contexte Admin (app_admin, id=6)
    RESET ROLE;
    SET LOCAL ROLE app_admin;
    PERFORM set_config('app.current_user_id', '6', true);

    SELECT COUNT(*) INTO v_admin_sees_both FROM public.v_observations_detail WHERE id_observation IN (7, 8);
    IF v_admin_sees_both <> 2 THEN
        RAISE EXCEPTION 'ECHEC TEST 2c : app_admin devrait voir les deux brouillons (vu=%)', v_admin_sees_both;
    END IF;
    RAISE NOTICE '[OK] TEST 2c : RLS app_admin (#6) supervise bien les brouillons #7 et #8';

    RESET ROLE;
END;
$$;

-- 3. Vérification trigger BEFORE INSERT ON evalue
DO $$
BEGIN
    SET LOCAL ROLE app_chercheur;
    PERFORM set_config('app.current_user_id', '3', true);

    BEGIN
        INSERT INTO public.evalue (id_utilisateur, id_observation, note, commentaire)
        VALUES (3, 6, 95, 'Tentative d''auto-évaluation de Dr. Vance');
        RAISE EXCEPTION 'ECHEC TEST 3 : Auto-évaluation aurait du être bloquée par le trigger';
    EXCEPTION WHEN insufficient_privilege THEN
        RAISE NOTICE '[OK] TEST 3 : Trigger anti auto-évaluation bloqué avec ERRCODE 42501 (%)', SQLERRM;
    END;

    RESET ROLE;
END;
$$;

-- 4. Vérification Procédure sp_soumettre_observation + Notif des chercheurs du domaine
DO $$
DECLARE
    v_tmp_obs_id INT;
    v_notif_cnt INT;
BEGIN
    BEGIN
        SET LOCAL ROLE app_user;
        PERFORM set_config('app.current_user_id', '1', true);

        INSERT INTO public.observation (
            titre, ra, declinaison, temps_exposition_sec, indice_bortle, id_utilisateur, id_corps, statut_validation
        )
        VALUES ('Test soumission M31 temporaire', '00h 42m 44s', '+41° 16'' 09"', 3600, 3, 1, 1, 'BROUILLON')
        RETURNING id_observation INTO v_tmp_obs_id;

        CALL public.sp_soumettre_observation(v_tmp_obs_id);

        -- Vérification en tant que chercheur #3 (spécialiste Galaxies)
        RESET ROLE;
        SET LOCAL ROLE app_chercheur;
        PERFORM set_config('app.current_user_id', '3', true);

        SELECT COUNT(*) INTO v_notif_cnt
        FROM public.notification
        WHERE id_observation = v_tmp_obs_id AND id_destinataire = 3;

        IF v_notif_cnt <> 1 THEN
            RAISE EXCEPTION 'ECHEC TEST 4 : Dr. Vance (#3) aurait du recevoir une notif (reçu=%)', v_notif_cnt;
        END IF;

        RAISE NOTICE '[OK] TEST 4 : sp_soumettre_observation a passé #% en SOUMISE et notifié Dr. Vance (#3)', v_tmp_obs_id;

        RAISE EXCEPTION '__ROLLBACK_TEST_4__';
    EXCEPTION WHEN OTHERS THEN
        IF SQLERRM <> '__ROLLBACK_TEST_4__' THEN
            RAISE;
        END IF;
    END;
    RESET ROLE;
END;
$$;

-- 5. Vérification Procédure sp_certifier_observation (< 2 evals & moyenne < 70 puis OK)
DO $$
DECLARE
    v_mv_before INT;
    v_mv_after INT;
BEGIN
    SET LOCAL ROLE app_chercheur;
    PERFORM set_config('app.current_user_id', '3', true);

    -- 5a : Refus < 2 évaluations (Obs #4)
    BEGIN
        CALL public.sp_certifier_observation(4, 'VALIDEE');
        RAISE EXCEPTION 'ECHEC TEST 5a : Obs #4 (1 éval) aurait dû être refusée';
    EXCEPTION WHEN raise_exception THEN
        RAISE NOTICE '[OK] TEST 5a : Refus < 2 évaluations (%)', SQLERRM;
    END;

    -- 5b : Refus moyenne < 70 (Obs #5)
    BEGIN
        CALL public.sp_certifier_observation(5, 'VALIDEE');
        RAISE EXCEPTION 'ECHEC TEST 5b : Obs #5 (moyenne 56) aurait dû être refusée';
    EXCEPTION WHEN raise_exception THEN
        RAISE NOTICE '[OK] TEST 5b : Refus moyenne < 70 (%)', SQLERRM;
    END;

    -- 5c : Succès sur Obs #3 + preuve de rafraîchissement auto de la vue matérialisée
    BEGIN
        SELECT nb_validees INTO v_mv_before FROM public.mv_stats_utilisateurs WHERE id_utilisateur = 1;
        CALL public.sp_certifier_observation(3, 'VALIDEE');
        SELECT nb_validees INTO v_mv_after FROM public.mv_stats_utilisateurs WHERE id_utilisateur = 1;

        IF v_mv_after <> v_mv_before + 1 THEN
            RAISE EXCEPTION 'ECHEC TEST 5c : mv_stats_utilisateurs non rafraîchie (avant=%, après=%)', v_mv_before, v_mv_after;
        END IF;
        RAISE NOTICE '[OK] TEST 5c : Certification Obs #3 réussie et mv_stats_utilisateurs rafraîchie automatiquement (% -> % validées)', v_mv_before, v_mv_after;

        RAISE EXCEPTION '__ROLLBACK_TEST_5C__';
    EXCEPTION WHEN OTHERS THEN
        IF SQLERRM <> '__ROLLBACK_TEST_5C__' THEN
            RAISE;
        END IF;
    END;

    RESET ROLE;
END;
$$;

-- 6. Vérification Fonction SQL fn_note_globale_compte
SELECT
    u.id_utilisateur,
    u.nom,
    u.role,
    public.fn_note_globale_compte(u.id_utilisateur) AS note_globale,
    public.fn_score_reputation(u.id_utilisateur) AS score_reputation
FROM public.v_utilisateurs_public u
ORDER BY score_reputation DESC;


-- 7. Vérification Requête complexe
EXPLAIN (ANALYZE, BUFFERS)
WITH stats_par_objet AS (
    SELECT
        c.id_corps,
        c.code_catalogue,
        c.nom_commun,
        cat.nom_categorie,
        COUNT(DISTINCT o.id_observation) AS nb_obs_validees,
        ROUND(AVG(e.note), 2) AS moyenne_notes,
        ROUND(SUM(o.temps_exposition_sec) / 3600.0, 2) AS heures_integration,
        ROUND(AVG(o.indice_bortle), 2) AS bortle_moyen
    FROM public.observation o
    JOIN public.corps_celeste c ON c.id_corps = o.id_corps
    JOIN public.categorie cat ON cat.id_categorie = c.id_categorie
    LEFT JOIN public.evalue e ON e.id_observation = o.id_observation
    WHERE o.statut_validation = 'VALIDEE'
    GROUP BY c.id_corps, c.code_catalogue, c.nom_commun, cat.nom_categorie
)
SELECT
    code_catalogue,
    nom_commun,
    nom_categorie,
    nb_obs_validees,
    moyenne_notes,
    heures_integration,
    bortle_moyen,
    RANK() OVER (PARTITION BY nom_categorie ORDER BY moyenne_notes DESC NULLS LAST, nb_obs_validees DESC) AS rang_categorie
FROM stats_par_objet
ORDER BY nom_categorie, rang_categorie;
