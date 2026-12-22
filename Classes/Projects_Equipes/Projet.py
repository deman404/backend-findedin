from dataclasses import dataclass, field
from datetime import date
from math import isfinite
from uuid import UUID, uuid4

from ..Enumerations import StatutProjet
from ..Utilisateurs.Users import Utilisateur
from .Document import Document
from .PosteRecherche import PosteRecherche
from ..Financement.Financement import Financement
from .MembreEquipe import MembreEquipe


@dataclass(kw_only=True)
class Projet:
    id: UUID = field(default_factory=uuid4)
    titre: str
    description: str
    domaine: str
    budgetRequis: float
    dateDebut: date
    dateFin: date
    statut: StatutProjet = StatutProjet.BROUILLON
    membres: dict[UUID, MembreEquipe] = field(default_factory=dict, init=False)

    porteurId: UUID | None = field(default=None, init=False)
    postes: list[PosteRecherche] = field(default_factory=list, init=False)
    documents: list[Document] = field(default_factory=list, init=False)
    financements: list[Financement] = field(default_factory=list, init=False)

    def ajouterPoste(self, poste: PosteRecherche) -> None:
        if poste.projetId is not None or any(p.id == poste.id for p in self.postes):
            raise ValueError("Poste déjà rattaché")
        poste.projetId = self.id
        self.postes.append(poste)

    def ajouterDocument(self, document: Document) -> None:
        if document.projetId is not None or any(d.id == document.id for d in self.documents):
            raise ValueError("Document déjà rattaché")
        document.projetId = self.id
        self.documents.append(document)

    def __post_init__(self) -> None:
        if self.dateFin < self.dateDebut:
            raise ValueError("La fin du projet précède son début")
        if not isfinite(self.budgetRequis) or self.budgetRequis < 0:
            raise ValueError("Le budget doit être fini et positif ou nul")

    def ajouterMembre(self, utilisateur: Utilisateur, role: str) -> MembreEquipe:
        if not role.strip():
            raise ValueError("Le rôle est obligatoire")
        if utilisateur.id in self.membres:
            self.membres[utilisateur.id].role = role.strip()
        else:
            self.membres[utilisateur.id] = MembreEquipe(
                role=role, utilisateurId=utilisateur.id, projetId=self.id
            )
        return self.membres[utilisateur.id]

    def publier(self) -> None:
        if self.porteurId is None:
            raise ValueError("Porteur du projet manquant")
        if self.statut != StatutProjet.BROUILLON:
            raise ValueError("Seul un brouillon peut être publié")
        self.statut = StatutProjet.OUVERT

    def cloturer(self) -> None:
        if self.statut not in (StatutProjet.OUVERT, StatutProjet.EN_COURS):
            raise ValueError("Le projet doit être ouvert ou en cours")
        self.statut = StatutProjet.TERMINE
