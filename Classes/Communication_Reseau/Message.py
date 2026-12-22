from dataclasses import dataclass, field
from datetime import date as Date
from uuid import UUID, uuid4


@dataclass(kw_only=True)
class Message:
    id: UUID = field(default_factory=uuid4)
    contenu: str
    dateEnvoi: Date = field(default_factory=Date.today)
    lu: bool = False
    expediteur: UUID
    conversationId: UUID
