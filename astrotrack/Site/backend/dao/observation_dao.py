"""
DAO pour les observations, le catalogue céleste, les utilisateurs et les notifications.
"""

from models import (
    CorpsCeleste,
    Observation,
    RoleUtilisateur,
    StatutObservation,
    TypeCorpsCeleste,
    Utilisateur,
)
from .base_dao import (
    BadRequestBusinessError,
    BaseDAO,
    ForbiddenBusinessError,
    NotFoundError,
)


def row_to_observation(row):
    """Transforme une ligne SQL de v_observations_detail en objet Observation"""
    return Observation(
        id=row["id_observation"],
        auteur_id=row["auteur_id"],
        auteur_nom=row["auteur_nom"],
        corps_celeste_id=row["corps_celeste_id"],
        corps_celeste_designation=row["corps_celeste_designation"],
        corps_celeste_nom=row["corps_celeste_nom"],
        titre=row["titre"],
        ra=row["ra"],
        dec=row["dec"],
        temps_exposition_sec=row["temps_exposition_sec"],
        materiel_optique=row["materiel_optique"],
        indice_bortle=row["indice_bortle"],
        image_url=row["image_url"],
        notes_techniques=row["notes_techniques"],
        date_acquisition=row["date_acquisition"],
        statut=StatutObservation(row["statut"]),
        nb_evaluations=row["nb_evaluations"],
        note_moyenne=row["note_moyenne"],
        date_creation=row["date_creation"],
    )


class ObservationDAO(BaseDAO):
    """Accès base de données pour les observations, objets célestes, comptes et notifications"""

    def list_users(self, ctx):
        """Retourne les utilisateurs via la vue publique (sans mot de passe)"""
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
                    COALESCE(m.score_reputation, u.score_reputation) AS score_reputation,
                    u.avatar_initiales
                FROM public.v_utilisateurs_public u
                LEFT JOIN public.mv_stats_utilisateurs m
                    ON m.id_utilisateur = u.id_utilisateur
                ORDER BY u.id_utilisateur ASC
                """
            )
            rows = cur.fetchall()

        return [
            Utilisateur(
                id=r["id_utilisateur"],
                nom=r["nom"],
                email=r["email"],
                role=RoleUtilisateur(r["role"]),
                affiliation=r["affiliation"],
                specialite=r["specialite"],
                score_reputation=r["score_reputation"],
                avatar_initiales=r["avatar_initiales"],
            )
            for r in rows
        ]

    def get_user(self, user_id, ctx):
        """Retourne un utilisateur par son id"""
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
                    COALESCE(m.score_reputation, u.score_reputation) AS score_reputation,
                    u.avatar_initiales
                FROM public.v_utilisateurs_public u
                LEFT JOIN public.mv_stats_utilisateurs m
                    ON m.id_utilisateur = u.id_utilisateur
                WHERE u.id_utilisateur = %s
                """,
                (user_id,),
            )
            row = cur.fetchone()

        if not row:
            raise NotFoundError(f"Utilisateur #{user_id} introuvable")

        return Utilisateur(
            id=row["id_utilisateur"],
            nom=row["nom"],
            email=row["email"],
            role=RoleUtilisateur(row["role"]),
            affiliation=row["affiliation"],
            specialite=row["specialite"],
            score_reputation=row["score_reputation"],
            avatar_initiales=row["avatar_initiales"],
        )

    def list_corps_celestes(self, ctx):
        """Retourne le catalogue des corps célestes avec leur catégorie"""
        with self._transaction(ctx) as cur:
            cur.execute(
                """
                SELECT
                    c.id_corps,
                    c.code_catalogue,
                    c.nom_commun,
                    cat.code_type,
                    c.constellation,
                    c.ascension_droite,
                    c.declinaison,
                    c.magnitude_apparente
                FROM public.corps_celeste c
                JOIN public.categorie cat ON cat.id_categorie = c.id_categorie
                ORDER BY c.id_corps ASC
                """
            )
            rows = cur.fetchall()

        return [
            CorpsCeleste(
                id=r["id_corps"],
                designation=r["code_catalogue"],
                nom_commun=r["nom_commun"],
                type_objet=TypeCorpsCeleste(r["code_type"]),
                constellation=r["constellation"],
                ra_ref=r["ascension_droite"],
                dec_ref=r["declinaison"],
                magnitude=float(r["magnitude_apparente"]),
            )
            for r in rows
        ]

    def create_corps_celeste(self, payload, ctx):
        """Ajoute un corps céleste dans le catalogue"""
        with self._transaction(ctx) as cur:
            cur.execute(
                "SELECT id_categorie FROM public.categorie WHERE code_type = %s LIMIT 1",
                (payload.type_objet.value,),
            )
            cat_row = cur.fetchone()
            if not cat_row:
                raise BadRequestBusinessError(
                    f"Catégorie introuvable pour le type {payload.type_objet.value}"
                )

            cur.execute(
                """
                INSERT INTO public.corps_celeste (
                    code_catalogue, nom_commun, constellation,
                    ascension_droite, declinaison, magnitude_apparente, id_categorie
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING
                    id_corps, code_catalogue, nom_commun, constellation,
                    ascension_droite, declinaison, magnitude_apparente
                """,
                (
                    payload.designation.strip().upper(),
                    payload.nom_commun.strip(),
                    payload.constellation.strip(),
                    payload.ra_ref.strip(),
                    payload.dec_ref.strip(),
                    payload.magnitude,
                    cat_row["id_categorie"],
                ),
            )
            r = cur.fetchone()

        return CorpsCeleste(
            id=r["id_corps"],
            designation=r["code_catalogue"],
            nom_commun=r["nom_commun"],
            type_objet=payload.type_objet,
            constellation=r["constellation"],
            ra_ref=r["ascension_droite"],
            dec_ref=r["declinaison"],
            magnitude=float(r["magnitude_apparente"]),
        )

    def list_observations(self, ctx, statut=None, corps_celeste_id=None, auteur_id=None, search=None):
        """Liste les observations visibles"""
        search_pattern = f"%{search.strip()}%" if search and search.strip() else None
        statut_val = statut.value if statut else None

        with self._transaction(ctx) as cur:
            cur.execute(
                """
                SELECT *
                FROM public.v_observations_detail
                WHERE (%s::VARCHAR IS NULL OR statut = %s::VARCHAR)
                  AND (%s::INT IS NULL OR corps_celeste_id = %s::INT)
                  AND (%s::INT IS NULL OR auteur_id = %s::INT)
                  AND (
                      %s::TEXT IS NULL
                      OR titre ILIKE %s::TEXT
                      OR corps_celeste_designation ILIKE %s::TEXT
                      OR corps_celeste_nom ILIKE %s::TEXT
                      OR auteur_nom ILIKE %s::TEXT
                      OR materiel_optique ILIKE %s::TEXT
                  )
                ORDER BY id_observation DESC
                """,
                (
                    statut_val, statut_val,
                    corps_celeste_id, corps_celeste_id,
                    auteur_id, auteur_id,
                    search_pattern, search_pattern, search_pattern,
                    search_pattern, search_pattern, search_pattern,
                ),
            )
            rows = cur.fetchall()

        return [row_to_observation(r) for r in rows]

    def get_observation(self, obs_id, ctx):
        """Retourne une observation si elle est visible par l'utilisateur"""
        with self._transaction(ctx) as cur:
            cur.execute(
                "SELECT * FROM public.v_observations_detail WHERE id_observation = %s",
                (obs_id,),
            )
            row = cur.fetchone()

        if not row:
            raise NotFoundError(f"Observation #{obs_id} introuvable ou inaccessible")
        return row_to_observation(row)

    def _sync_equipements(self, cur, obs_id, materiel_optique):
        """Met à jour les équipements liés à une observation (table observation_equipement)"""
        parts = [p.strip() for p in materiel_optique.split("+") if p.strip()]
        if not parts:
            parts = ["Configuration optique standard"]

        cur.execute(
            "DELETE FROM public.observation_equipement WHERE id_observation = %s",
            (obs_id,),
        )
        for model_name in parts[:5]:
            cur.execute(
                "SELECT id_equipement FROM public.equipement WHERE nom_modele = %s",
                (model_name[:100],),
            )
            eq_row = cur.fetchone()
            if eq_row:
                eq_id = eq_row["id_equipement"]
            else:
                cur.execute(
                    """
                    INSERT INTO public.equipement (nom_modele, type_equipement)
                    VALUES (%s, %s)
                    RETURNING id_equipement
                    """,
                    (model_name[:100], "Matériel optique"),
                )
                eq_id = cur.fetchone()["id_equipement"]

            cur.execute(
                """
                INSERT INTO public.observation_equipement (id_observation, id_equipement)
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING
                """,
                (obs_id, eq_id),
            )

    def create_observation(self, payload, ctx):
        """Crée une observation en BROUILLON"""
        if payload.statut not in (StatutObservation.BROUILLON, StatutObservation.SOUMISE):
            raise BadRequestBusinessError(
                "Une nouvelle observation doit être créée au statut BROUILLON ou SOUMISE"
            )

        with self._transaction(ctx) as cur:
            cur.execute(
                """
                INSERT INTO public.observation (
                    titre, date_obs, statut_validation, chemin_photo,
                    ra, declinaison, temps_exposition_sec, indice_bortle,
                    notes_techniques, id_utilisateur, id_corps
                )
                VALUES (%s, %s::TIMESTAMP, 'BROUILLON', %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id_observation
                """,
                (
                    payload.titre,
                    f"{payload.date_acquisition} 22:00:00",
                    payload.image_url or "/photos/obs_2_corps_2.jpg",
                    payload.ra,
                    payload.dec,
                    payload.temps_exposition_sec,
                    payload.indice_bortle,
                    payload.notes_techniques,
                    ctx.user_id,
                    payload.corps_celeste_id,
                ),
            )
            obs_id = cur.fetchone()["id_observation"]
            self._sync_equipements(cur, obs_id, payload.materiel_optique)

            if payload.statut == StatutObservation.SOUMISE:
                cur.execute("CALL public.sp_soumettre_observation(%s)", (obs_id,))

            cur.execute(
                "SELECT * FROM public.v_observations_detail WHERE id_observation = %s",
                (obs_id,),
            )
            row = cur.fetchone()

        return row_to_observation(row)

    def update_observation(self, obs_id, payload, ctx):
        """Modifie un brouillon appartenant à l'utilisateur actif"""
        date_obs = f"{payload.date_acquisition} 22:00:00" if payload.date_acquisition else None

        with self._transaction(ctx) as cur:
            cur.execute(
                """
                SELECT id_observation, id_utilisateur, statut_validation
                FROM public.observation
                WHERE id_observation = %s
                """,
                (obs_id,),
            )
            existing = cur.fetchone()
            if not existing:
                raise NotFoundError(f"Observation #{obs_id} introuvable ou inaccessible")
            if ctx.role != RoleUtilisateur.ADMIN and existing["id_utilisateur"] != ctx.user_id:
                raise ForbiddenBusinessError(
                    "Accès refusé : vous ne pouvez modifier que vos propres observations"
                )
            if ctx.role != RoleUtilisateur.ADMIN and existing["statut_validation"] != "BROUILLON":
                raise BadRequestBusinessError(
                    "Modification impossible : seule une observation au statut BROUILLON peut être éditée"
                )

            cur.execute(
                """
                UPDATE public.observation
                SET
                    titre = COALESCE(%s, titre),
                    id_corps = COALESCE(%s, id_corps),
                    ra = COALESCE(%s, ra),
                    declinaison = COALESCE(%s, declinaison),
                    temps_exposition_sec = COALESCE(%s, temps_exposition_sec),
                    indice_bortle = COALESCE(%s, indice_bortle),
                    chemin_photo = COALESCE(%s, chemin_photo),
                    notes_techniques = COALESCE(%s, notes_techniques),
                    date_obs = COALESCE(%s::TIMESTAMP, date_obs)
                WHERE id_observation = %s
                """,
                (
                    payload.titre,
                    payload.corps_celeste_id,
                    payload.ra,
                    payload.dec,
                    payload.temps_exposition_sec,
                    payload.indice_bortle,
                    payload.image_url,
                    payload.notes_techniques,
                    date_obs,
                    obs_id,
                ),
            )

            if payload.materiel_optique:
                self._sync_equipements(cur, obs_id, payload.materiel_optique)

            cur.execute(
                "SELECT * FROM public.v_observations_detail WHERE id_observation = %s",
                (obs_id,),
            )
            row = cur.fetchone()

        return row_to_observation(row)

    def submit_observation(self, obs_id, ctx):
        """Appelle la procédure sp_soumettre_observation (BROUILLON -> SOUMISE + notifications)"""
        with self._transaction(ctx) as cur:
            cur.execute("CALL public.sp_soumettre_observation(%s)", (obs_id,))
            cur.execute(
                "SELECT * FROM public.v_observations_detail WHERE id_observation = %s",
                (obs_id,),
            )
            row = cur.fetchone()

        if not row:
            raise NotFoundError(f"Observation #{obs_id} introuvable")
        return row_to_observation(row)

    def delete_observation(self, obs_id, ctx):
        """Supprime un brouillon appartenant à l'utilisateur actif"""
        with self._transaction(ctx) as cur:
            cur.execute(
                """
                SELECT id_observation, id_utilisateur, statut_validation
                FROM public.observation
                WHERE id_observation = %s
                """,
                (obs_id,),
            )
            existing = cur.fetchone()
            if not existing:
                raise NotFoundError(f"Observation #{obs_id} introuvable")
            if ctx.role != RoleUtilisateur.ADMIN and existing["id_utilisateur"] != ctx.user_id:
                raise ForbiddenBusinessError(
                    "Accès refusé : vous ne pouvez supprimer que vos propres brouillons"
                )

            cur.execute(
                "DELETE FROM public.observation WHERE id_observation = %s",
                (obs_id,),
            )
            if cur.rowcount == 0:
                raise BadRequestBusinessError(
                    "Suppression impossible : seule une observation au statut BROUILLON peut être supprimé"
                )

    def list_notifications(self, ctx):
        """Retourne les notifications de l'utilisateur actif"""
        with self._transaction(ctx) as cur:
            cur.execute(
                """
                SELECT
                    id_notification,
                    id_destinataire,
                    id_observation,
                    message,
                    est_lue,
                    TO_CHAR(date_creation, 'YYYY-MM-DD HH24:MI') AS date_creation
                FROM public.notification
                ORDER BY id_notification DESC
                LIMIT 20
                """
            )
            return list(cur.fetchall())

    def mark_notification_read(self, notif_id, ctx):
        """Marque une notification comme lue"""
        with self._transaction(ctx) as cur:
            cur.execute(
                """
                UPDATE public.notification
                SET est_lue = TRUE
                WHERE id_notification = %s
                RETURNING
                    id_notification,
                    id_destinataire,
                    id_observation,
                    message,
                    est_lue,
                    TO_CHAR(date_creation, 'YYYY-MM-DD HH24:MI') AS date_creation
                """,
                (notif_id,),
            )
            row = cur.fetchone()
        if not row:
            raise NotFoundError(f"Notification #{notif_id} introuvable")
        return dict(row)

    def mark_all_notifications_read(self, ctx):
        """Marque toutes les notifications non lues comme lues"""
        with self._transaction(ctx) as cur:
            cur.execute("UPDATE public.notification SET est_lue = TRUE WHERE est_lue = FALSE")
            return {"updated": cur.rowcount}
