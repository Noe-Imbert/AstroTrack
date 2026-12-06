# Modèle Pydantic Utilisateur

from enum import Enum
from pydantic import BaseModel, Field


class RoleUtilisateur(str, Enum):
    """Les 3 rôles fonctionnels"""

    AMATEUR = "AMATEUR"
    CHERCHEUR = "CHERCHEUR"
    ADMIN = "ADMIN"


class Utilisateur(BaseModel):
    """Représentation d'un utilisateur"""

    id: int = Field(..., ge=1, description="Identifiant unique de l'utilisateur")
    nom: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=150)
    role: RoleUtilisateur
    affiliation: str = Field(..., max_length=150)
    specialite: str = Field(..., max_length=150)
    score_reputation: int = Field(default=0, ge=0)
    avatar_initiales: str = Field(..., min_length=1, max_length=4)
