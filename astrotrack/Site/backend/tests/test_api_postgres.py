"""
Tests d'intégration complets AstroTrack (FastAPI + DAO PostgreSQL + RLS + 3 rôles).
Exécution : python -m pytest astrotrack/Site/backend/tests/test_api_postgres.py -v
"""

from pathlib import Path
import sys

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import app # noqa: E402

client = TestClient(app)


def headers(user_id: int, role: str) -> dict[str, str]:
    return {"X-User-Id": str(user_id), "X-User-Role": role}


def test_health_and_referentials():
    assert client.get("/api/health").status_code == 200
    users = client.get("/api/utilisateurs", headers=headers(1, "AMATEUR")).json()
    roles = {u["role"] for u in users}
    assert {"AMATEUR", "CHERCHEUR", "ADMIN"}.issubset(roles)
    assert all("mot_de_passe" not in u for u in users)

    corps = client.get("/api/corps-celestes", headers=headers(1, "AMATEUR")).json()
    assert len(corps) >= 11


def test_rls_isolation_across_3_roles():
    # Lucas (#1 AMATEUR) voit son brouillon #7 mais PAS le brouillon #8 de Camille
    obs_lucas = client.get("/api/observations", headers=headers(1, "AMATEUR")).json()
    ids_lucas = {o["id"] for o in obs_lucas}
    assert 7 in ids_lucas
    assert 8 not in ids_lucas

    # Camille (#2 AMATEUR) voit son brouillon #8 mais PAS le brouillon #7 de Lucas
    obs_camille = client.get("/api/observations", headers=headers(2, "AMATEUR")).json()
    ids_camille = {o["id"] for o in obs_camille}
    assert 8 in ids_camille
    assert 7 not in ids_camille

    # Admin (#6 ADMIN) voit les deux brouillons (#7 et #8)
    obs_admin = client.get("/api/observations", headers=headers(6, "ADMIN")).json()
    ids_admin = {o["id"] for o in obs_admin}
    assert 7 in ids_admin and 8 in ids_admin


def test_business_rule_403_self_evaluation_and_amateur_eval():
    # Dr. Éléna Vance (#3) tente d'évaluer sa propre observation #6 -> HTTP 403
    res_self = client.post(
        "/api/evaluations",
        headers=headers(3, "CHERCHEUR"),
        json={"observation_id": 6, "note": 95, "commentaire": "Test auto-évaluation interdite"},
    )
    assert res_self.status_code == 403
    assert "Auto-évaluation interdite" in res_self.json()["detail"]

    # Lucas (#1 AMATEUR) tente d'évaluer -> HTTP 403 (droits app_user sans INSERT sur evalue)
    res_amateur = client.post(
        "/api/evaluations",
        headers=headers(1, "AMATEUR"),
        json={"observation_id": 4, "note": 80, "commentaire": "Tentative évaluation amateur"},
    )
    assert res_amateur.status_code == 403


def test_business_rule_400_certification_constraints():
    # Obs #4 n'a qu'1 évaluation -> 400
    res_nb = client.post(
        "/api/observations/4/certifier",
        headers=headers(3, "CHERCHEUR"),
        json={"decision": "VALIDEE"},
    )
    assert res_nb.status_code == 400
    assert "2 évaluations" in res_nb.json()["detail"]

    # Obs #5 a 2 évaluations mais moyenne 56 < 70 -> 400
    res_avg = client.post(
        "/api/observations/5/certifier",
        headers=headers(3, "CHERCHEUR"),
        json={"decision": "VALIDEE"},
    )
    assert res_avg.status_code == 400
    assert "70/100" in res_avg.json()["detail"]


def test_lifecycle_draft_submit_notify_and_mv_refresh():
    # 1. KPIs avant création
    stats_before = client.get("/api/statistiques", headers=headers(1, "AMATEUR")).json()
    total_before = stats_before["kpis"]["total_observations"]

    # 2. Lucas (#1) crée un brouillon sur M31 (Galaxie -> domaine de Dr. Vance #3)
    created = client.post(
        "/api/observations",
        headers=headers(1, "AMATEUR"),
        json={
            "titre": "Test pytest M31 soumission auto",
            "corps_celeste_id": 1,
            "ra": "00h 42m 44s",
            "dec": "+41° 16' 09\"",
            "temps_exposition_sec": 3600,
            "materiel_optique": "Askar FRA400 f/5.6 + ZWO ASI2600MC Pro",
            "indice_bortle": 3,
            "image_url": "/photos/obs_2_corps_2.jpg",
            "notes_techniques": "Test intégration pytest",
            "date_acquisition": "2026-11-28",
            "statut": "BROUILLON",
        },
    )
    assert created.status_code == 201
    obs_id = created.json()["id"]

    # 3. Soumission via procédure sp_soumettre_observation -> passe en SOUMISE + notifie Dr. Vance (#3)
    submitted = client.post(
        f"/api/observations/{obs_id}/soumettre",
        headers=headers(1, "AMATEUR"),
    )
    assert submitted.status_code == 200
    assert submitted.json()["statut"] == "SOUMISE"

    # 4. Vérifier que Dr. Vance (#3) a reçu la notification de son domaine
    notifs = client.get("/api/notifications", headers=headers(3, "CHERCHEUR")).json()
    assert any(n["id_observation"] == obs_id for n in notifs)

    # 5. Vérifier le rafraîchissement automatique de la vue matérialisée mv_stats_objets
    stats_after = client.get("/api/statistiques", headers=headers(1, "AMATEUR")).json()
    assert stats_after["kpis"]["total_observations"] == total_before + 1
    assert len(stats_after["palmares_categories"]) >= 1

    # 6. Vérifier la fonction SQL fn_note_globale_compte dans /api/profil/1
    profil = client.get("/api/profil/1", headers=headers(1, "AMATEUR")).json()
    assert "note_globale" in profil and profil["note_globale"] is not None

    # 7. Nettoyage en tant qu'ADMIN (l'amateur ne peut pas supprimer une observation SOUMISE)
    del_amateur = client.delete(f"/api/observations/{obs_id}", headers=headers(1, "AMATEUR"))
    assert del_amateur.status_code in (400, 403, 404)

    del_admin = client.delete(f"/api/observations/{obs_id}", headers=headers(6, "ADMIN"))
    assert del_admin.status_code == 204


def test_admin_refresh_stats_privilege():
    # Amateur interdit (403), Admin autorisé (200)
    res_user = client.post("/api/admin/refresh-stats", headers=headers(1, "AMATEUR"))
    assert res_user.status_code == 403

    res_admin = client.post("/api/admin/refresh-stats", headers=headers(6, "ADMIN"))
    assert res_admin.status_code == 200


def test_all_observation_images_load_http_200():
    # Vérifie que chaque image référencée en BDD est bien servie en HTTP 200
    obs_list = client.get("/api/observations", headers=headers(6, "ADMIN")).json()
    unique_urls = sorted({o["image_url"] for o in obs_list})
    assert len(unique_urls) >= 10
    for url in unique_urls:
        resp = client.get(url)
        assert resp.status_code == 200, f"Image introuvable: {url}"
