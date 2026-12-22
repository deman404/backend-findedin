from dataclasses import dataclass, field
from datetime import date as Date
from uuid import UUID, uuid4


@dataclass(kw_only=True)
class Notification:
    id: UUID = field(default_factory=uuid4)
    type: str
    contenu: str
    date: Date = field(default_factory=Date.today)
    lue: bool = False
