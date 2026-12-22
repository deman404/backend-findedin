from typing import TYPE_CHECKING
from dataclasses import dataclass, field
from uuid import UUID, uuid4

from ..Enumerations import StatutPoste


if TYPE_CHECKING:
    from ..Candidature import Candidature


@dataclass(kw_only=True)
class PosteRecherche:
    id: UUID = field(default_factory=uuid4)
    titre: str
    description: str
    typeContrat: str
    statut: StatutPoste = StatutPoste.OUVERT
    projetId: UUID | None = field(default=None, init=False)
    candidatures: list["Candidature"] = field(default_factory=list, init=False, repr=False, compare=False)
