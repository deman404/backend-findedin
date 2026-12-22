from dataclasses import dataclass, field
from datetime import date
from uuid import UUID, uuid4


@dataclass(kw_only=True)
class Experience:
    id: UUID = field(default_factory=uuid4)
    titre: str
    entreprise: str
    dateDebut: date
    dateFin: date
    description: str
    profilId: UUID | None = field(default=None, init=False)
