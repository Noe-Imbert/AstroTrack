# Classe mère des DAO

from contextlib import contextmanager
import os
from pathlib import Path

from dotenv import load_dotenv
import psycopg
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from models import RoleUtilisateur

# Charge le fichier .env à la racine du projet s'il existe
_PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(_PROJECT_ROOT / ".env")


class UserContext:
    """Infos de l'utilisateur connecté"""

    def __init__(self, user_id, role):
        self.user_id = user_id
        self.role = role


class DAOError(Exception):
    """Erreur de base renvoyée par un DAO avec un code HTTP"""

    status_code = 500

    def __init__(self, detail, status_code=None):
        super().__init__(detail)
        self.detail = detail
        if status_code is not None:
            self.status_code = status_code


class BadRequestBusinessError(DAOError):
    status_code = 400


class ForbiddenBusinessError(DAOError):
    status_code = 403


class NotFoundError(DAOError):
    status_code = 404


_POOL = None


def _build_conninfo():
    """Construit l'URL de connexion PostgreSQL à partir du fichier .env"""
    database_url = os.getenv("DATABASE_URL", "").strip()
    if database_url:
        return database_url

    return make_conninfo(
        host=os.getenv("PGHOST", "127.0.0.1"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "astrotrack"),
        user=os.getenv("PGUSER", "astro_app"),
        password=os.getenv("PGPASSWORD", "astro_app_dev_pwd"),
    )


def get_connection_pool():
    """Crée et retourne le pool de connexions astro_app"""
    global _POOL
    if _POOL is None:
        _POOL = ConnectionPool(
            conninfo=_build_conninfo(),
            min_size=1,
            max_size=10,
            kwargs={"row_factory": dict_row},
            open=True,
        )
    return _POOL


def close_connection_pool():
    """Ferme le pool de connexions à l'arrêt du serveur"""
    global _POOL
    if _POOL is not None:
        _POOL.close()
        _POOL = None


def translate_pg_error(exception):
    """Traduit les codes d'erreur PostgreSQL en erreur HTTP"""
    full_msg = str(exception).strip()
    msg = full_msg.splitlines()[0] if full_msg else "Erreur PostgreSQL"
    code = exception.sqlstate

    if code == "42501":
        if "row-level security" in msg.lower():
            return ForbiddenBusinessError("Accès refusé: vous n'avez pas les droits requis")
        if "permission denied" in msg.lower():
            return ForbiddenBusinessError("Erreur: privilèges insuffisants pour ce rôle")
        return ForbiddenBusinessError(msg)

    if code == "P0002":
        return NotFoundError(msg)

    if code == "23505":
        if "evalue_pkey" in full_msg:
            return BadRequestBusinessError("Vous avez déjà évalué cette observation")
        return BadRequestBusinessError(f"Erreur d'unicité : {msg}")

    if code == "23514":
        return BadRequestBusinessError(f"Valeur invalide : {msg}")

    if code == "23503":
        return BadRequestBusinessError(f"Référence invalide : {msg}")

    if code == "P0001":
        return BadRequestBusinessError(msg)

    return DAOError(f"Erreur base de données : {msg}", status_code=500)


class BaseDAO:
    """Classe mère partagée par tous les DAO"""

    def __init__(self, pool=None):
        self._pool = pool

    def get_pool(self):
        return self._pool if self._pool is not None else get_connection_pool()

    @contextmanager
    def _transaction(self, ctx):
        """
        Ouvre une transaction, applique le rôle de l'utilisateur
        et enregistre son id pour les règles RLS et les procédures
        """
        try:
            with self.get_pool().connection() as conn:
                with conn.transaction():
                    with conn.cursor() as cur:
                        if ctx.role == RoleUtilisateur.AMATEUR:
                            cur.execute("SET LOCAL ROLE app_user")
                        elif ctx.role == RoleUtilisateur.CHERCHEUR:
                            cur.execute("SET LOCAL ROLE app_chercheur")
                        elif ctx.role == RoleUtilisateur.ADMIN:
                            cur.execute("SET LOCAL ROLE app_admin")
                        else:
                            raise ForbiddenBusinessError(f"Rôle non reconnu : {ctx.role}")

                        cur.execute(
                            "SELECT set_config('app.current_user_id', %s, true)",
                            (str(ctx.user_id),),
                        )
                        yield cur
        except DAOError:
            raise
        except psycopg.Error as exc:
            raise translate_pg_error(exc) from exc
