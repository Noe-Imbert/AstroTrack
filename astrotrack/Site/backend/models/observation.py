# Modèle Pydantic Observation

from datetime import date
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class StatutObservation(str, Enum):
    """Cycle de vie d'une observation"""

    BROUILLON = "BROUILLON"
    SOUMISE = "SOUMISE"
    VALIDEE = "VALIDEE"
    REJETEE = "REJETEE"


class ObservationCreate(BaseModel):
    """Payload de création d'une observation par un utilisateur"""

    titre: str = Field(..., min_length=3, max_length=140)
    corps_celeste_id: int = Field(..., ge=1)
    ra: str = Field(..., min_length=2, max_length=40, description="Ascension droite (RA)")
    dec: str = Field(..., min_length=2, max_length=40, description="Déclinaison (DEC)")
    temps_exposition_sec: int = Field(..., gt=0, le=360000, description="Temps d'exposition total en secondes")
    materiel_optique: str = Field(..., min_length=2, max_length=160)
    indice_bortle: int = Field(..., ge=1, le=9, description="Échelle de pollution lumineuse Bortle (1 à 9)")
    image_url: str = Field(default="/photos/obs_2_corps_2.jpg", max_length=500)
    notes_techniques: str = Field(default="", max_length=1200)
    date_acquisition: str = Field(default_factory=lambda: date.today().isoformat())
    statut: StatutObservation = Field(default=StatutObservation.BROUILLON)


class ObservationUpdate(BaseModel):
    """Payload de mise à jour d'un brouillon d'observation"""

    titre: Optional[str] = Field(default=None, min_length=3, max_length=140)
    corps_celeste_id: Optional[int] = Field(default=None, ge=1)
    ra: Optional[str] = Field(default=None, min_length=2, max_length=40)
    dec: Optional[str] = Field(default=None, min_length=2, max_length=40)
    temps_exposition_sec: Optional[int] = Field(default=None, gt=0, le=360000)
    materiel_optique: Optional[str] = Field(default=None, min_length=2, max_length=160)
    indice_bortle: Optional[int] = Field(default=None, ge=1, le=9)
    image_url: Optional[str] = Field(default=None, max_length=500)
    notes_techniques: Optional[str] = Field(default=None, max_length=1200)
    date_acquisition: Optional[str] = None


class Observation(BaseModel):
    """Représentation complète d'une observation"""

    id: int = Field(..., ge=1)
    auteur_id: int = Field(..., ge=1)
    auteur_nom: str
    corps_celeste_id: int = Field(..., ge=1)
    corps_celeste_designation: str
    corps_celeste_nom: str
    titre: str
    ra: str
    dec: str
    temps_exposition_sec: int
    materiel_optique: str
    indice_bortle: int
    image_url: str
    notes_techniques: str
    date_acquisition: str
    statut: StatutObservation
    nb_evaluations: int = Field(default=0, ge=0)
    note_moyenne: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    date_creation: str
