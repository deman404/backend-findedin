from dataclasses import dataclass, field
from datetime import date
from uuid import UUID, uuid4


@dataclass(kw_only=True)
class Document:
    id: UUID = field(default_factory=uuid4)
    nom: str
    type: str
    url: str
    dateUpload: date = field(default_factory=date.today)
    projetId: UUID | None = field(default=None, init=False)
