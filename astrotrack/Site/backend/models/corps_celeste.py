# Modèle Pydantic `CorpsCeleste`.

from enum import Enum
from pydantic import BaseModel, Field


class TypeCorpsCeleste(str, Enum):
    """Catégories d'objets célestes"""

    GALAXIE = "GALAXIE"
    NEBULEUSE = "NEBULEUSE"
    AMAS = "AMAS"
    PLANETE = "PLANETE"
    AUTRE = "AUTRE"


class CorpsCelesteCreate(BaseModel):
    """Payload de création d'un nouveau corps céleste dans le catalogue"""

    designation: str = Field(..., min_length=2, max_length=32, description="Ex: M101, NGC 7000")
    nom_commun: str = Field(..., min_length=2, max_length=120)
    type_objet: TypeCorpsCeleste
    constellation: str = Field(default="Non renseignée", min_length=2, max_length=80)
    ra_ref: str = Field(..., min_length=2, max_length=30)
    dec_ref: str = Field(..., min_length=2, max_length=30)
    magnitude: float = Field(default=6.0)


class CorpsCeleste(BaseModel):
    """Objet astronomique référencé dans le catalogue"""

    id: int = Field(..., ge=1)
    designation: str = Field(..., min_length=2, max_length=32, description="Ex: M31, M42, NGC 2237")
    nom_commun: str = Field(..., min_length=2, max_length=120)
    type_objet: TypeCorpsCeleste
    constellation: str = Field(..., min_length=2, max_length=80)
    ra_ref: str = Field(..., description="Ascension droite de référence (ex: 00h 42m 44s)")
    dec_ref: str = Field(..., description="Déclinaison de référence (ex: +41° 16' 09\")")
    magnitude: float = Field(..., description="Magnitude apparente")
