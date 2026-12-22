from dataclasses import dataclass, field
from datetime import date as Date
from uuid import UUID, uuid4

from .Message import Message


@dataclass(kw_only=True)
class Conversation:
    id: UUID = field(default_factory=uuid4)
    dateCreation: Date = field(default_factory=Date.today)
    messages: list[Message] = field(default_factory=list, init=False)

    participants: frozenset[UUID]

    def __post_init__(self) -> None:
        self.participants = frozenset(self.participants)
        if len(self.participants) < 2:
            raise ValueError("Deux participants au minimum")

    def envoyerMessage(self, contenu: str, *, expediteur: UUID) -> Message:
        if expediteur not in self.participants:
            raise ValueError("Expéditeur absent de la conversation")
        if not contenu.strip():
            raise ValueError("Message vide")
        message = Message(conversationId=self.id, contenu=contenu, expediteur=expediteur)
        self.messages.append(message)
        return message
