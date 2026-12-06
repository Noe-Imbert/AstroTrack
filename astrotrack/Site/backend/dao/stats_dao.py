# DAO pour les statistiques, les classements et le profil utilisateur

from models import RoleUtilisateur
from .base_dao import BaseDAO, NotFoundError, UserContext


class StatsDAO(BaseDAO):
    """Accès aux statistiques globales et au profil utilisateur"""

    def get_global_stats(self, ctx=None):
        """Retourne les compteurs globaux, la répartition par objet et les classements"""
        effective_ctx = ctx or UserContext(user_id=1, role=RoleUtilisateur.AMATEUR)

        with self._transaction(effective_ctx) as cur:
            # 1. Compteurs globaux depuis la vue mv_stats_objets
            cur.execute(
                """
                SELECT
                    COALESCE(SUM(total), 0)::INT AS total_observations,
                    COALESCE(SUM(validees), 0)::INT AS nb_validees,
                    COALESCE(SUM(soumises), 0)::INT AS nb_soumises,
                    COALESCE(SUM(rejetees), 0)::INT AS nb_rejetees,
                    ROUND(COALESCE(SUM(total_expo_sec), 0) / 3600.0, 1)::FLOAT AS temps_exposition_total_heures
                FROM public.mv_stats_objets
                """
            )
            stats_row = cur.fetchone()

            cur.execute(
                """
                SELECT
                    COUNT(*)::INT AS nb_evaluations,
                    COALESCE(ROUND(AVG(note), 1), 0)::FLOAT AS note_moyenne_globale
                FROM public.evalue
                """
            )
            eval_row = cur.fetchone()

            # 2. Répartition par corps céleste depuis mv_stats_objets
            cur.execute(
                """
                SELECT
                    corps_celeste_id,
                    designation,
                    nom_commun,
                    type_objet,
                    total,
                    validees,
                    note_moyenne::FLOAT AS note_moyenne
                FROM public.mv_stats_objets
                ORDER BY total DESC, corps_celeste_id ASC
                """
            )
            par_objet = list(cur.fetchall())

            #3. Classements depuis mv_stats_utilisateurs + fonction fn_note_globale_compte
            cur.execute(
                """
                SELECT
                    m.id_utilisateur AS user_id,
                    m.nom,
                    m.role,
                    m.affiliation,
                    m.avatar_initiales,
                    m.nb_observations,
                    m.nb_validees,
                    m.nb_evaluations,
                    m.note_moyenne_recue::FLOAT AS note_moyenne,
                    m.score_reputation,
                    public.fn_note_globale_compte(m.id_utilisateur)::FLOAT AS note_globale
                FROM public.mv_stats_utilisateurs m
                WHERE m.role = 'AMATEUR'
                ORDER BY m.score_reputation DESC, m.id_utilisateur ASC
                """
            )
            classement_amateurs = list(cur.fetchall())

            cur.execute(
                """
                SELECT
                    m.id_utilisateur AS user_id,
                    m.nom,
                    m.role,
                    m.affiliation,
                    m.avatar_initiales,
                    m.nb_observations,
                    m.nb_validees,
                    m.nb_evaluations,
                    m.note_moyenne_recue::FLOAT AS note_moyenne,
                    m.score_reputation,
                    public.fn_note_globale_compte(m.id_utilisateur)::FLOAT AS note_globale
                FROM public.mv_stats_utilisateurs m
                WHERE m.role = 'CHERCHEUR'
                ORDER BY m.nb_evaluations DESC, m.score_reputation DESC
                """
            )
            classement_chercheurs = list(cur.fetchall())

            # 4. Requête complexe : CTE + 3 jointures + calculs de stats + RANK()
            cur.execute(
                """
                WITH stats_par_objet AS (
                    SELECT
                        c.code_catalogue,
                        c.nom_commun,
                        cat.nom_categorie,
                        COUNT(DISTINCT o.id_observation)::INT AS nb_obs_validees,
                        ROUND(AVG(e.note), 1)::FLOAT AS moyenne_notes,
                        ROUND(SUM(o.temps_exposition_sec) / 3600.0, 1)::FLOAT AS heures_integration
                    FROM public.observation o
                    JOIN public.corps_celeste c ON c.id_corps = o.id_corps
                    JOIN public.categorie cat ON cat.id_categorie = c.id_categorie
                    LEFT JOIN public.evalue e ON e.id_observation = o.id_observation
                    WHERE o.statut_validation = 'VALIDEE'
                    GROUP BY c.code_catalogue, c.nom_commun, cat.nom_categorie
                )
                SELECT
                    code_catalogue,
                    nom_commun,
                    nom_categorie,
                    nb_obs_validees,
                    moyenne_notes,
                    heures_integration,
                    RANK() OVER (
                        PARTITION BY nom_categorie
                        ORDER BY moyenne_notes DESC NULLS LAST, nb_obs_validees DESC
                    )::INT AS rang_categorie
                FROM stats_par_objet
                ORDER BY nom_categorie ASC, rang_categorie ASC
                """
            )
            palmares_categories = list(cur.fetchall())

        traitees = stats_row["nb_validees"] + stats_row["nb_rejetees"]
        taux_validation = round((stats_row["nb_validees"] / traitees) * 100, 1) if traitees else 0.0

        return {
            "kpis": {
                "total_observations": stats_row["total_observations"],
                "nb_validees": stats_row["nb_validees"],
                "nb_soumises": stats_row["nb_soumises"],
                "nb_rejetees": stats_row["nb_rejetees"],
                "nb_evaluations": eval_row["nb_evaluations"],
                "taux_validation": taux_validation,
                "note_moyenne_globale": eval_row["note_moyenne_globale"],
                "temps_exposition_total_heures": stats_row["temps_exposition_total_heures"],
            },
            "repartition_statuts": {
                "VALIDEE": stats_row["nb_validees"],
                "SOUMISE": stats_row["nb_soumises"],
                "REJETEE": stats_row["nb_rejetees"],
            },
            "repartition_objets": par_objet,
            "classement_amateurs": classement_amateurs,
            "classement_chercheurs": classement_chercheurs,
            "palmares_categories": palmares_categories,
        }

    def get_user_profile_stats(self, user_id, ctx):
        """Retourne le profil d'un utilisateur avec ses notes, compteurs et dernières observations"""
        with self._transaction(ctx) as cur:
            cur.execute(
                """
                SELECT
                    u.id_utilisateur,
                    u.nom,
                    u.email,
                    u.role,
                    u.affiliation,
                    u.specialite,
                    u.avatar_initiales,
                    public.fn_score_reputation(u.id_utilisateur) AS score_reputation,
                    public.fn_note_globale_compte(u.id_utilisateur)::FLOAT AS note_globale,
                    COALESCE(m.nb_evaluations, 0) AS evaluations_donnees,
                    m.note_moyenne_recue::FLOAT AS note_moyenne_recue,
                    m.note_moyenne_donnee::FLOAT AS note_moyenne_donnee
                FROM public.v_utilisateurs_public u
                LEFT JOIN public.mv_stats_utilisateurs m
                    ON m.id_utilisateur = u.id_utilisateur
                WHERE u.id_utilisateur = %s
                """,
                (user_id,),
            )
            u_row = cur.fetchone()
            if not u_row:
                raise NotFoundError(f"Utilisateur #{user_id} introuvable")

            # Compteurs par statut
            cur.execute(
                """
                SELECT
                    COUNT(*) FILTER (WHERE statut = 'BROUILLON')::INT AS brouillons,
                    COUNT(*) FILTER (WHERE statut = 'SOUMISE')::INT AS soumises,
                    COUNT(*) FILTER (WHERE statut = 'VALIDEE')::INT AS validees,
                    COUNT(*) FILTER (WHERE statut = 'REJETEE')::INT AS rejetees
                FROM public.v_observations_detail
                WHERE auteur_id = %s
                """,
                (user_id,),
            )
            c_row = cur.fetchone()

            cur.execute(
                """
                SELECT *
                FROM public.v_observations_detail
                WHERE auteur_id = %s
                ORDER BY id_observation DESC
                LIMIT 12
                """,
                (user_id,),
            )
            dernieres_obs_rows = cur.fetchall()

            cur.execute(
                """
                SELECT
                    e.id_evaluation AS id,
                    e.id_observation AS observation_id,
                    e.id_utilisateur AS evaluateur_id,
                    u.nom AS evaluateur_nom,
                    e.note,
                    e.commentaire,
                    TO_CHAR(e.date_eval, 'YYYY-MM-DD') AS date_evaluation
                FROM public.evalue e
                JOIN public.v_utilisateurs_public u
                    ON u.id_utilisateur = e.id_utilisateur
                WHERE e.id_utilisateur = %s
                ORDER BY e.date_eval DESC, e.id_evaluation DESC
                LIMIT 10
                """,
                (user_id,),
            )
            dernieres_evals = list(cur.fetchall())

        reputation = u_row["score_reputation"]
        if u_row["role"] == "ADMIN":
            rang = "Administrateur Observatoire"
        elif reputation >= 500:
            rang = "Astrophysicien Référent"
        elif reputation >= 300:
            rang = "Observateur Certifié"
        elif reputation >= 150:
            rang = "Contributeur Confirmé"
        else:
            rang = "Explorateur Amateur"

        dernieres_observations = [
            {
                "id": r["id_observation"],
                "auteur_id": r["auteur_id"],
                "auteur_nom": r["auteur_nom"],
                "corps_celeste_id": r["corps_celeste_id"],
                "corps_celeste_designation": r["corps_celeste_designation"],
                "corps_celeste_nom": r["corps_celeste_nom"],
                "titre": r["titre"],
                "ra": r["ra"],
                "dec": r["dec"],
                "temps_exposition_sec": r["temps_exposition_sec"],
                "materiel_optique": r["materiel_optique"],
                "indice_bortle": r["indice_bortle"],
                "image_url": r["image_url"],
                "notes_techniques": r["notes_techniques"],
                "date_acquisition": r["date_acquisition"],
                "statut": r["statut"],
                "nb_evaluations": r["nb_evaluations"],
                "note_moyenne": r["note_moyenne"],
                "date_creation": r["date_creation"],
            }
            for r in dernieres_obs_rows
        ]

        return {
            "utilisateur": {
                "id": u_row["id_utilisateur"],
                "nom": u_row["nom"],
                "email": u_row["email"],
                "role": u_row["role"],
                "affiliation": u_row["affiliation"],
                "specialite": u_row["specialite"],
                "score_reputation": reputation,
                "avatar_initiales": u_row["avatar_initiales"],
            },
            "rang": rang,
            "note_globale": u_row["note_globale"],
            "compteurs": {
                "brouillons": c_row["brouillons"],
                "soumises": c_row["soumises"],
                "validees": c_row["validees"],
                "rejetees": c_row["rejetees"],
                "evaluations_donnees": u_row["evaluations_donnees"],
                "note_moyenne_recue": u_row["note_moyenne_recue"],
                "note_moyenne_donnee": u_row["note_moyenne_donnee"],
            },
            "dernieres_observations": dernieres_observations,
            "dernieres_evaluations": dernieres_evals,
        }

    def refresh_materialized_views(self, ctx):
        """Appelle la procédure sp_rafraichir_vues_stats()"""
        with self._transaction(ctx) as cur:
            cur.execute("CALL public.sp_rafraichir_vues_stats()")
        return {"status": "ok", "message": "Rafraichissement des vues matérialisées validé"}
