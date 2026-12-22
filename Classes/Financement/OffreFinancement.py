from dataclasses import dataclass, field
from datetime import date
from uuid import UUID, uuid4

from .Financement import Financement
from ..Enumerations import StatutOffre, TypeFinancement


@dataclass(kw_only=True)
class OffreFinancement:
    id: UUID = field(default_factory=uuid4)
    titre: str
    montant: float
    type: TypeFinancement
    conditions: str
    dateLimite: date
    statut: StatutOffre = StatutOffre.OUVERTE
    porteurId: UUID | None = field(default=None, init=False)
    financements: list[Financement] = field(default_factory=list, init=False)
