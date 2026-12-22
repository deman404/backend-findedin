from dataclasses import dataclass, field
from uuid import UUID

from ..Financement.OffreFinancement import OffreFinancement
from ..Enumerations import StatutOffre
from datetime import date
from math import isfinite
from ..Projects_Equipes.Projet import Projet
from ..Projects_Equipes.MembreEquipe import MembreEquipe
from .Users import Utilisateur


@dataclass(kw_only=True)
class PorteurProjet(Utilisateur):
    organisation: str
    poste: str
    projets: dict[UUID, Projet] = field(default_factory=dict, init=False, repr=False)
    offres: dict[UUID, OffreFinancement] = field(default_factory=dict, init=False, repr=False)

    def creerProjet(self, projet: Projet) -> UUID:
        if projet.porteurId is not None or projet.id in self.projets:
            raise ValueError("Projet déjà enregistré")
        projet.porteurId = self.id
        self.projets[projet.id] = projet
        return projet.id

    def publierOffre(self, offre: OffreFinancement) -> UUID:
        if offre.porteurId is not None or offre.id in self.offres:
            raise ValueError("Offre déjà publiée")
        if offre.dateLimite < date.today() or offre.statut != StatutOffre.OUVERTE:
            raise ValueError("Offre expirée ou fermée")
        if not isfinite(offre.montant) or offre.montant <= 0:
            raise ValueError("Montant invalide")
        offre.porteurId = self.id
        self.offres[offre.id] = offre
        return offre.id

    def gererEquipe(self, projet: UUID | Projet) -> dict[UUID, MembreEquipe]:
        identifiant = projet.id if isinstance(projet, Projet) else projet
        if identifiant not in self.projets:
            raise ValueError("Projet inconnu pour ce porteur")
        return self.projets[identifiant].membres

    champsProfil = {"organisation", "poste"}
