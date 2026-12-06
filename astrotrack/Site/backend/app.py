# AstroTrack - API REST FastAPI.

from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from dao import DAOError, EvaluationDAO, ObservationDAO, StatsDAO, UserContext
from dao.base_dao import close_connection_pool
from models import (
    CertificationRequest,
    CorpsCelesteCreate,
    EvaluationCreate,
    ObservationCreate,
    ObservationUpdate,
    RoleUtilisateur,
    StatutObservation,
)


@asynccontextmanager
async def lifespan(_app):
    yield
    close_connection_pool()


app = FastAPI(title="AstroTrack API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

observation_dao = ObservationDAO()
evaluation_dao = EvaluationDAO()
stats_dao = StatsDAO()


@app.exception_handler(DAOError)
async def dao_error_handler(_request, exc):
    """Renvoie les erreurs PostgreSQL & métier en JSON avec le bon code HTTP"""
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


def get_user_context(
    x_user_id: int = Header(default=1, alias="X-User-Id"),
    x_user_role: RoleUtilisateur = Header(default=RoleUtilisateur.AMATEUR, alias="X-User-Role"),
):
    """Récupère l'utilisateur actif et son rôle depuis les headers HTTP."""
    return UserContext(user_id=x_user_id, role=x_user_role)


# Utilisateurs, catalogue céleste & notifications
@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "AstroTrack API"}


@app.get("/api/utilisateurs")
def list_utilisateurs(ctx=Depends(get_user_context)):
    return observation_dao.list_users(ctx=ctx)


@app.get("/api/corps-celestes")
def list_corps_celestes(ctx=Depends(get_user_context)):
    return observation_dao.list_corps_celestes(ctx=ctx)


@app.post("/api/corps-celestes", status_code=201)
def create_corps_celeste(payload: CorpsCelesteCreate, ctx=Depends(get_user_context)):
    return observation_dao.create_corps_celeste(payload=payload, ctx=ctx)


@app.post("/api/photos/upload")
async def upload_observation_photo(file: UploadFile = File(...)):
    """Enregistre une photo dans media/photos et renvoie son URL."""
    ext = Path(file.filename or "").suffix.lower()
    if ext not in {".jpg", ".jpeg", ".png", ".webp"}:
        raise HTTPException(
            status_code=400,
            detail="Format d'image non supporté (autorisés : .jpg, .jpeg, .png, .webp).",
        )
    PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"obs_upload_{uuid4().hex[:12]}{ext}"
    dest = PHOTOS_DIR / filename
    content = await file.read()
    if len(content) > 15 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Fichier trop volumineux (max 15 Mo).")
    dest.write_bytes(content)
    return {"image_url": f"/photos/{filename}"}


@app.get("/api/notifications")
def list_notifications(ctx=Depends(get_user_context)):
    return observation_dao.list_notifications(ctx=ctx)


@app.post("/api/notifications/lire-tout")
def mark_all_notifications_read(ctx=Depends(get_user_context)):
    return observation_dao.mark_all_notifications_read(ctx=ctx)


@app.post("/api/notifications/{notif_id}/lire")
def mark_notification_read(notif_id: int, ctx=Depends(get_user_context)):
    return observation_dao.mark_notification_read(notif_id=notif_id, ctx=ctx)


# Observations

@app.get("/api/observations")
def list_observations(
    statut: StatutObservation = None,
    corps_celeste_id: int = None,
    auteur_id: int = None,
    search: str = None,
    ctx=Depends(get_user_context),
):
    return observation_dao.list_observations(
        ctx=ctx,
        statut=statut,
        corps_celeste_id=corps_celeste_id,
        auteur_id=auteur_id,
        search=search,
    )


@app.get("/api/observations/{obs_id}")
def get_observation(obs_id: int, ctx=Depends(get_user_context)):
    return observation_dao.get_observation(obs_id=obs_id, ctx=ctx)


@app.post("/api/observations", status_code=201)
def create_observation(payload: ObservationCreate, ctx=Depends(get_user_context)):
    return observation_dao.create_observation(payload=payload, ctx=ctx)


@app.put("/api/observations/{obs_id}")
def update_observation(obs_id: int, payload: ObservationUpdate, ctx=Depends(get_user_context)):
    return observation_dao.update_observation(obs_id=obs_id, payload=payload, ctx=ctx)


@app.post("/api/observations/{obs_id}/soumettre")
def submit_observation(obs_id: int, ctx=Depends(get_user_context)):
    return observation_dao.submit_observation(obs_id=obs_id, ctx=ctx)


@app.delete("/api/observations/{obs_id}", status_code=204)
def delete_observation(obs_id: int, ctx=Depends(get_user_context)):
    observation_dao.delete_observation(obs_id=obs_id, ctx=ctx)


# Évaluations & Certification

@app.get("/api/observations/{obs_id}/evaluations")
def list_observation_evaluations(obs_id: int, ctx=Depends(get_user_context)):
    return evaluation_dao.list_evaluations_for_observation(obs_id=obs_id, ctx=ctx)


@app.post("/api/evaluations", status_code=201)
def create_evaluation(payload: EvaluationCreate, ctx=Depends(get_user_context)):
    return evaluation_dao.create_evaluation(payload=payload, ctx=ctx)


@app.post("/api/observations/{obs_id}/certifier")
def certify_observation(obs_id: int, payload: CertificationRequest, ctx=Depends(get_user_context)):
    return evaluation_dao.certify_observation(obs_id=obs_id, decision=payload.decision, ctx=ctx)


# Statistiques, profil & admin

@app.get("/api/statistiques")
def get_statistiques(ctx=Depends(get_user_context)):
    return stats_dao.get_global_stats(ctx=ctx)


@app.get("/api/profil/{user_id}")
def get_profil(user_id: int, ctx=Depends(get_user_context)):
    return stats_dao.get_user_profile_stats(user_id=user_id, ctx=ctx)


@app.post("/api/admin/refresh-stats")
def refresh_stats(ctx=Depends(get_user_context)):
    return stats_dao.refresh_materialized_views(ctx=ctx)


# Fichiers statiques (photos et site frontend)

PHOTOS_DIR = Path(__file__).resolve().parent / "media" / "photos"
if PHOTOS_DIR.exists():
    app.mount("/photos", StaticFiles(directory=str(PHOTOS_DIR)), name="photos")

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
