from collections.abc import Mapping
from dataclasses import dataclass, field
from math import isfinite
from datetime import date
from decimal import Decimal

from ..Financement.OffreFinancement import OffreFinancement
from ..Financement.Financement import Financement
from ..Enumerations import StatutOffre
from uuid import UUID

from ..Enumerations import StatutFinancement, StatutProjet
from ..Projects_Equipes.Projet import Projet
from .Users import Utilisateur


@dataclass(kw_only=True)
class Investisseur(Utilisateur):
    typeInvestisseur: str
    budgetMax: float
    catalogue: Mapping[UUID, Projet] = field(default_factory=dict, repr=False)
    financements: list[Financement] = field(default_factory=list, init=False, repr=False)

    def __post_init__(self) -> None:
        if not isfinite(self.budgetMax) or self.budgetMax < 0:
            raise ValueError("Budget maximal invalide")
        super().__post_init__()

    def consulterProjets(self) -> list[UUID]:
        return [k for k, p in self.catalogue.items() if p.statut == StatutProjet.OUVERT]

    def financerProjet(self, projet: UUID | Projet, offre: OffreFinancement,
                       montant: float, contrepartie: str = "") -> Financement:
        if isinstance(projet, UUID):
            projet = self.catalogue[projet]
        if projet.statut != StatutProjet.OUVERT or projet.porteurId is None:
            raise ValueError("Projet non ouvert")
        if offre.porteurId != projet.porteurId or offre.statut != StatutOffre.OUVERTE:
            raise ValueError("Offre indisponible pour ce projet")
        if offre.dateLimite < date.today() or not isfinite(montant) or montant <= 0:
            raise ValueError("Offre expirée ou montant invalide")
        for plafond, engagements in ((self.budgetMax, self.financements),
                                     (offre.montant, offre.financements),
                                     (projet.budgetRequis, projet.financements)):
            total = sum(Decimal(str(f.montant)) for f in engagements
                        if f.statut != StatutFinancement.REFUSE)
            if total + Decimal(str(montant)) > Decimal(str(plafond)):
                raise ValueError("Budget disponible dépassé")
        financement = Financement(investisseurId=self.id, projetId=projet.id,
                                   offreId=offre.id, montant=montant, contrepartie=contrepartie)
        self.financements.append(financement)
        offre.financements.append(financement)
        projet.financements.append(financement)
        return financement

    champsProfil = {"typeInvestisseur"}
