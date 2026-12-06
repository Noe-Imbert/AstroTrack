# DAO pour les évaluations et la certification des observations.


from models import Evaluation
from .base_dao import BaseDAO, NotFoundError
from .observation_dao import row_to_observation


class EvaluationDAO(BaseDAO):
    """Accès base de données pour les évaluations et la certification"""

    def list_evaluations_for_observation(self, obs_id, ctx):
        """Retourne les évaluations d'une observation visible par l'utilisateur"""
        with self._transaction(ctx) as cur:
            cur.execute(
                "SELECT id_observation FROM public.v_observations_detail WHERE id_observation = %s",
                (obs_id,),
            )
            if not cur.fetchone():
                raise NotFoundError(f"Observation #{obs_id} introuvable")

            cur.execute(
                """
                SELECT
                    e.id_evaluation,
                    e.id_observation,
                    e.id_utilisateur AS evaluateur_id,
                    u.nom AS evaluateur_nom,
                    e.note,
                    e.commentaire,
                    TO_CHAR(e.date_eval, 'YYYY-MM-DD') AS date_evaluation
                FROM public.evalue e
                JOIN public.v_utilisateurs_public u
                    ON u.id_utilisateur = e.id_utilisateur
                WHERE e.id_observation = %s
                ORDER BY e.date_eval DESC, e.id_evaluation DESC
                """,
                (obs_id,),
            )
            rows = cur.fetchall()

        return [
            Evaluation(
                id=r["id_evaluation"],
                observation_id=r["id_observation"],
                evaluateur_id=r["evaluateur_id"],
                evaluateur_nom=r["evaluateur_nom"],
                note=r["note"],
                commentaire=r["commentaire"],
                date_evaluation=r["date_evaluation"],
            )
            for r in rows
        ]

    def create_evaluation(self, payload, ctx):
        """Ajoute une évaluation dans evalue"""
        with self._transaction(ctx) as cur:
            cur.execute(
                """
                INSERT INTO public.evalue (id_utilisateur, id_observation, note, commentaire)
                VALUES (%s, %s, %s, %s)
                RETURNING
                    id_evaluation,
                    id_observation,
                    id_utilisateur AS evaluateur_id,
                    note,
                    commentaire,
                    TO_CHAR(date_eval, 'YYYY-MM-DD') AS date_evaluation
                """,
                (
                    ctx.user_id,
                    payload.observation_id,
                    payload.note,
                    payload.commentaire.strip(),
                ),
            )
            inserted = cur.fetchone()

            cur.execute(
                "SELECT nom FROM public.v_utilisateurs_public WHERE id_utilisateur = %s",
                (ctx.user_id,),
            )
            user_row = cur.fetchone()

        return Evaluation(
            id=inserted["id_evaluation"],
            observation_id=inserted["id_observation"],
            evaluateur_id=inserted["evaluateur_id"],
            evaluateur_nom=user_row["nom"] if user_row else f"Utilisateur #{ctx.user_id}",
            note=inserted["note"],
            commentaire=inserted["commentaire"],
            date_evaluation=inserted["date_evaluation"],
        )

    def certify_observation(self, obs_id, decision, ctx):
        """Appelle la procédure sp_certifier_observation"""
        with self._transaction(ctx) as cur:
            cur.execute(
                "CALL public.sp_certifier_observation(%s, %s)",
                (obs_id, decision.value),
            )
            cur.execute(
                "SELECT * FROM public.v_observations_detail WHERE id_observation = %s",
                (obs_id,),
            )
            row = cur.fetchone()

        if not row:
            raise NotFoundError(f"Observation #{obs_id} introuvable")
        return row_to_observation(row)
