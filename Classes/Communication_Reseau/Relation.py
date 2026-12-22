from dataclasses import dataclass, field
from datetime import date as Date
from uuid import UUID, uuid4

from ..Enumerations import StatutRelation


@dataclass(kw_only=True)
class Relation:
    id: UUID = field(default_factory=uuid4)
    dateCreation: Date = field(default_factory=Date.today)
    statut: StatutRelation = StatutRelation.EN_ATTENTE

    demandeurId: UUID
    destinataireId: UUID

    def accepter(self, utilisateurId: UUID) -> None:
        if utilisateurId != self.destinataireId or self.statut != StatutRelation.EN_ATTENTE:
            raise ValueError("Acceptation impossible")
        self.statut = StatutRelation.ACCEPTEE

    def bloquer(self, utilisateurId: UUID) -> None:
        if utilisateurId not in (self.demandeurId, self.destinataireId):
            raise ValueError("Utilisateur étranger à la relation")
        self.statut = StatutRelation.BLOQUEE
