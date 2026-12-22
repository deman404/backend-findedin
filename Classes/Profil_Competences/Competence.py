from dataclasses import dataclass, field
from uuid import UUID, uuid4


@dataclass(kw_only=True)
class Competence:
    id: UUID = field(default_factory=uuid4)
    nom: str
    categorie: str
