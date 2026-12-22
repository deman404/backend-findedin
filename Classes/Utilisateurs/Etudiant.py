from dataclasses import dataclass, field
from ..Projects_Equipes.PosteRecherche import PosteRecherche
from ..Enumerations import StatutPoste

from ..Candidature import Candidature
from ..Projects_Equipes.Projet import Projet
from .Users import Utilisateur


@dataclass(kw_only=True)
class Etudiant(Utilisateur):
    universite: str
    niveauEtude: str
    domaine: str
    anneesExperience: int
    candidatures: list[Candidature] = field(default_factory=list, init=False, repr=False)

    def postuler(self, projet: Projet, message: str = "", *,
                 poste: PosteRecherche | None = None) -> Candidature:
        if poste is None:
            ouverts = [p for p in projet.postes if p.statut == StatutPoste.OUVERT]
            if len(ouverts) != 1:
                raise ValueError("Sélectionnez un poste ouvert")
            poste = ouverts[0]
        for candidature in self.candidatures:
            if candidature.projet is projet and candidature.poste is poste:
                return candidature
        candidature = Candidature(projet=projet, poste=poste, etudiant=self, message=message)
        self.candidatures.append(candidature)
        poste.candidatures.append(candidature)
        return candidature

    champsProfil = {"universite", "niveauEtude", "domaine", "anneesExperience"}


Students = Etudiant
