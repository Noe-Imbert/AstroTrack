# Modèle Pydantic Evaluation

from typing import Optional
from pydantic import BaseModel, Field
from .observation import StatutObservation


class EvaluationCreate(BaseModel):
    """Payload de création d'une évaluation scientifique"""

    observation_id: int = Field(..., ge=1)
    note: int = Field(..., ge=0, le=100, description="Note scientifique sur 100")
    commentaire: str = Field(..., min_length=5, max_length=1000)


class CertificationRequest(BaseModel):
    """Payload de certification finale (VALIDEE ou REJETEE) d'une observation"""

    decision: StatutObservation
    motif: Optional[str] = Field(default=None, max_length=500)


class Evaluation(BaseModel):
    """Représentation complète d'une évaluation scientifique"""

    id: int = Field(..., ge=1)
    observation_id: int = Field(..., ge=1)
    evaluateur_id: int = Field(..., ge=1)
    evaluateur_nom: str
    note: int = Field(..., ge=0, le=100)
    commentaire: str
    date_evaluation: str
