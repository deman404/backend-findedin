from dataclasses import dataclass, field
from datetime import date
from uuid import UUID, uuid4


@dataclass(kw_only=True)
class Formation:
    id: UUID = field(default_factory=uuid4)
    diplome: str
    etablissement: str
    dateDebut: date
    dateFin: date
    profilId: UUID | None = field(default=None, init=False)
