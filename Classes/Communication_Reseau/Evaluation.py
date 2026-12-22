from dataclasses import dataclass, field
from datetime import date as Date
from uuid import UUID, uuid4


@dataclass(kw_only=True)
class Evaluation:
    id: UUID = field(default_factory=uuid4)
    note: int
    commentaire: str
    date: Date = field(default_factory=Date.today)
    evaluateurId: UUID
    utilisateurEvalueId: UUID
