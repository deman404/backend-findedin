from dataclasses import dataclass, field
from datetime import date
from uuid import UUID, uuid4

from .Enumerations import StatutCandidature, StatutPoste, StatutProjet
from .Projects_Equipes.PosteRecherche import PosteRecherche
from .Projects_Equipes.MembreEquipe import MembreEquipe
from .Utilisateurs.Users import Utilisateur
from .Projects_Equipes.Projet import Projet


@dataclass(kw_only=True)
class Candidature:
    id: UUID = field(default_factory=uuid4)
    message: str = ""
    dateCandidature: date = field(default_factory=date.today)
    statut: StatutCandidature = StatutCandidature.EN_ATTENTE
    projet: Projet = field(repr=False)
    poste: PosteRecherche
    etudiant: Utilisateur = field(repr=False, compare=False)
    membreEquipe: MembreEquipe | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        if not any(p is self.poste for p in self.projet.postes):
            raise ValueError("Poste étranger au projet")
        self._verifierOuverture()

    def _verifierOuverture(self) -> None:
        if self.projet.statut != StatutProjet.OUVERT or self.poste.statut != StatutPoste.OUVERT:
            raise ValueError("Projet ou poste fermé")
        if self.statut != StatutCandidature.EN_ATTENTE or self.etudiant.id in self.projet.membres:
            raise ValueError("Candidature déjà traitée ou étudiant déjà membre")

    def accepter(self) -> MembreEquipe:
        self._verifierOuverture()
        membre = self.projet.ajouterMembre(self.etudiant, self.poste.titre)
        membre.candidatureId = self.id
        self.membreEquipe = membre
        self.statut = StatutCandidature.ACCEPTEE
        self.poste.statut = StatutPoste.POURVU
        for autre in self.poste.candidatures:
            if autre.statut == StatutCandidature.EN_ATTENTE:
                autre.refuser()
        return membre

    def refuser(self) -> None:
        if self.statut != StatutCandidature.EN_ATTENTE:
            raise ValueError("Candidature déjà traitée")
        self.statut = StatutCandidature.REFUSEE
