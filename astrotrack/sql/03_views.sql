-- 03_views.sql

-- 1. Vue publique des utilisateurs
CREATE OR REPLACE VIEW public.v_utilisateurs_public
WITH (security_invoker = true) AS
SELECT
    u.id_utilisateur,
    u.nom,
    u.email,
    u.pseudo,
    u.role,
    u.affiliation,
    u.specialite,
    u.domaine_categorie_id,
    u.score_reputation,
    u.avatar_initiales
FROM public.utilisateur u;

-- 2. Vue détaillée des observations
CREATE OR REPLACE VIEW public.v_observations_detail
WITH (security_invoker = true) AS
SELECT
    o.id_observation,
    o.id_utilisateur AS auteur_id,
    u.nom AS auteur_nom,
    o.id_corps AS corps_celeste_id,
    c.code_catalogue AS corps_celeste_designation,
    c.nom_commun AS corps_celeste_nom,
    cat.code_type AS corps_celeste_type,
    o.titre,
    o.ra,
    o.declinaison AS dec,
    o.temps_exposition_sec,
    COALESCE(eq.materiel_optique, 'Configuration optique standard') AS materiel_optique,
    o.indice_bortle,
    o.chemin_photo AS image_url,
    o.notes_techniques,
    TO_CHAR(o.date_obs, 'YYYY-MM-DD') AS date_acquisition,
    o.statut_validation AS statut,
    COALESCE(ev.nb_evaluations, 0)::INT AS nb_evaluations,
    ev.note_moyenne,
    TO_CHAR(o.date_creation, 'YYYY-MM-DD') AS date_creation,
    o.date_obs
FROM public.observation o
JOIN public.utilisateur u
    ON u.id_utilisateur = o.id_utilisateur
JOIN public.corps_celeste c
    ON c.id_corps = o.id_corps
JOIN public.categorie cat
    ON cat.id_categorie = c.id_categorie
LEFT JOIN LATERAL (
    SELECT STRING_AGG(e.nom_modele, ' + ' ORDER BY e.id_equipement) AS materiel_optique
    FROM public.observation_equipement oe
    JOIN public.equipement e ON e.id_equipement = oe.id_equipement
    WHERE oe.id_observation = o.id_observation
) eq ON TRUE
LEFT JOIN LATERAL (
    SELECT
        COUNT(*)::INT AS nb_evaluations,
        ROUND(AVG(e.note), 1)::FLOAT AS note_moyenne
    FROM public.evalue e
    WHERE e.id_observation = o.id_observation
) ev ON TRUE;

-- 3. Vue matérialisée : Statistiques & réputation par utilisateur
CREATE MATERIALIZED VIEW public.mv_stats_utilisateurs AS
WITH obs_agg AS (
    SELECT
        o.id_utilisateur,
        COUNT(*) FILTER (WHERE o.statut_validation <> 'BROUILLON')::INT AS nb_observations,
        COUNT(*) FILTER (WHERE o.statut_validation = 'VALIDEE')::INT AS nb_validees,
        COUNT(*) FILTER (WHERE o.statut_validation = 'SOUMISE')::INT AS nb_soumises,
        COUNT(*) FILTER (WHERE o.statut_validation = 'REJETEE')::INT AS nb_rejetees,
        COALESCE(SUM(o.temps_exposition_sec) FILTER (WHERE o.statut_validation <> 'BROUILLON'), 0)::BIGINT AS total_expo_sec
    FROM public.observation o
    GROUP BY o.id_utilisateur
),
eval_recues AS (
    SELECT
        o.id_utilisateur,
        ROUND(AVG(e.note), 1)::NUMERIC(5, 1) AS note_moyenne_recue,
        COALESCE(SUM(
            CASE
                WHEN o.statut_validation = 'VALIDEE' AND e.note > 70
                THEN (e.note - 70)
                ELSE 0
            END
        ), 0)::INT AS bonus_qualite
    FROM public.observation o
    JOIN public.evalue e ON e.id_observation = o.id_observation
    WHERE o.statut_validation <> 'BROUILLON'
    GROUP BY o.id_utilisateur
),
eval_donnees AS (
    SELECT
        e.id_utilisateur,
        COUNT(*)::INT AS nb_evaluations_donnees,
        ROUND(AVG(e.note), 1)::NUMERIC(5, 1) AS note_moyenne_donnee
    FROM public.evalue e
    GROUP BY e.id_utilisateur
)
SELECT
    u.id_utilisateur,
    u.nom,
    u.pseudo,
    u.role,
    u.affiliation,
    u.avatar_initiales,
    COALESCE(oa.nb_observations, 0) AS nb_observations,
    COALESCE(oa.nb_validees, 0) AS nb_validees,
    COALESCE(oa.nb_soumises, 0) AS nb_soumises,
    COALESCE(oa.nb_rejetees, 0) AS nb_rejetees,
    COALESCE(ed.nb_evaluations_donnees, 0) AS nb_evaluations,
    er.note_moyenne_recue,
    ed.note_moyenne_donnee,
    (
        COALESCE(oa.nb_validees, 0) * 100
        + COALESCE(oa.nb_soumises, 0) * 20
        + COALESCE(ed.nb_evaluations_donnees, 0) * 35
        + LEAST(COALESCE(er.bonus_qualite, 0) / 5, 250)
    )::INT AS score_reputation
FROM public.utilisateur u
LEFT JOIN obs_agg oa ON oa.id_utilisateur = u.id_utilisateur
LEFT JOIN eval_recues er ON er.id_utilisateur = u.id_utilisateur
LEFT JOIN eval_donnees ed ON ed.id_utilisateur = u.id_utilisateur
WITH DATA;

CREATE UNIQUE INDEX idx_mv_stats_utilisateurs_id
    ON public.mv_stats_utilisateurs (id_utilisateur);

-- ----------------------------------------------------------------------------
-- 4. Vue matérialisée : Statistiques analytiques par corps céleste
-- ----------------------------------------------------------------------------
CREATE MATERIALIZED VIEW public.mv_stats_objets AS
SELECT
    c.id_corps AS corps_celeste_id,
    c.code_catalogue AS designation,
    c.nom_commun,
    cat.code_type AS type_objet,
    COUNT(DISTINCT o.id_observation) FILTER (WHERE o.statut_validation <> 'BROUILLON')::INT AS total,
    COUNT(DISTINCT o.id_observation) FILTER (WHERE o.statut_validation = 'VALIDEE')::INT AS validees,
    COUNT(DISTINCT o.id_observation) FILTER (WHERE o.statut_validation = 'SOUMISE')::INT AS soumises,
    COUNT(DISTINCT o.id_observation) FILTER (WHERE o.statut_validation = 'REJETEE')::INT AS rejetees,
    ROUND(AVG(e.note) FILTER (WHERE o.statut_validation <> 'BROUILLON'), 1)::NUMERIC(5, 1) AS note_moyenne,
    COALESCE(SUM(o.temps_exposition_sec) FILTER (WHERE o.statut_validation <> 'BROUILLON'), 0)::BIGINT AS total_expo_sec
FROM public.corps_celeste c
JOIN public.categorie cat
    ON cat.id_categorie = c.id_categorie
LEFT JOIN public.observation o
    ON o.id_corps = c.id_corps
LEFT JOIN public.evalue e
    ON e.id_observation = o.id_observation
GROUP BY c.id_corps, c.code_catalogue, c.nom_commun, cat.code_type
WITH DATA;

CREATE UNIQUE INDEX idx_mv_stats_objets_id
    ON public.mv_stats_objets (corps_celeste_id);
