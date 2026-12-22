from dataclasses import dataclass, field
from datetime import date
from uuid import UUID, uuid4

from ..Enumerations import StatutMembre


@dataclass(kw_only=True)
class MembreEquipe:
    id: UUID = field(default_factory=uuid4)
    role: str
    utilisateurId: UUID
    projetId: UUID
    candidatureId: UUID | None = None
    dateAdhesion: date = field(default_factory=date.today)
    statut: StatutMembre = StatutMembre.ACTIF

    def __post_init__(self) -> None:
        self.role = self.role.strip()
        if not self.role:
            raise ValueError("Le rôle est obligatoire")
