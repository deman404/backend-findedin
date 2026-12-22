from dataclasses import dataclass, field
from datetime import date
from uuid import UUID, uuid4

from ..Enumerations import StatutFinancement


@dataclass(kw_only=True)
class Financement:
    id: UUID = field(default_factory=uuid4)
    montant: float
    dateFinancement: date = field(default_factory=date.today)
    statut: StatutFinancement = StatutFinancement.EN_ATTENTE
    contrepartie: str
    investisseurId: UUID
    projetId: UUID
    offreId: UUID
