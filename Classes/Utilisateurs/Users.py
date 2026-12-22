from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date
from uuid import UUID, uuid4

from pwdlib import PasswordHash

from ..Communication_Reseau.Conversation import Conversation
from ..Communication_Reseau.Evaluation import Evaluation
from ..Communication_Reseau.Message import Message
from ..Communication_Reseau.Notification import Notification
from ..Communication_Reseau.Relation import Relation
from ..Enumerations import Niveau, StatutCompte, StatutRelation
from ..Profil_Competences.Competence import Competence
from ..Profil_Competences.CompetenceUtilisateur import CompetenceUtilisateur
from ..Profil_Competences.Profil import Profil


_passwords = PasswordHash.recommended()


@dataclass(kw_only=True)
class Utilisateur(ABC):
    email: str
    motDePasse: str = field(repr=False)
    nom: str
    prenom: str
    statutCompte: StatutCompte
    id: UUID = field(default_factory=uuid4)
    photoProfil: str = ""
    bio: str = ""
    localisation: str = ""
    dateInscription: date = field(default_factory=date.today)
    profil: Profil = field(default_factory=Profil, init=False)
    conversations: dict[UUID, Conversation] = field(default_factory=dict, init=False, repr=False)
    notifications: list[Notification] = field(default_factory=list, init=False, repr=False)
    evaluations: list[Evaluation] = field(default_factory=list, init=False, repr=False)
    relations: dict[UUID, Relation] = field(default_factory=dict, init=False, repr=False)

    @property
    def competences(self) -> list[CompetenceUtilisateur]:
        return self.profil.competences

    def ajouterCompetence(
        self, competence: Competence, niveau: Niveau | None = None
    ) -> None:
        for entree in self.competences:
            if entree.competence.id == competence.id:
                if niveau is not None:
                    entree.niveau = niveau
                return
        self.competences.append(
            CompetenceUtilisateur(competence=competence, niveau=niveau or Niveau.DEBUTANT)
        )

    evaluationsEmises: list[Evaluation] = field(default_factory=list, init=False, repr=False)

    def __post_init__(self) -> None:
        if not self.motDePasse:
            raise ValueError("Mot de passe vide")
        self.motDePasse = _passwords.hash(self.motDePasse)

    def seConnecter(self, email: str, motDePasse: str) -> bool:
        return (
            self.statutCompte == StatutCompte.ACTIF
            and self.email.strip().casefold() == email.strip().casefold()
            and _passwords.verify(motDePasse, self.motDePasse)
        )

    @property
    @abstractmethod
    def champsProfil(self) -> set[str]:
        """Champs supplémentaires modifiables par chaque type de compte."""

    def modifierProfil(self, **modifications) -> None:
        communs = {"nom", "prenom", "photoProfil", "bio", "localisation"}
        profil = {"titre", "resume", "liens", "langues"}
        if modifications.keys() - (communs | profil | self.champsProfil):
            raise ValueError("Champ de profil non modifiable")
        for champ, valeur in modifications.items():
            if champ in {"liens", "langues"}:
                if not isinstance(valeur, list) or not all(isinstance(v, str) for v in valeur):
                    raise ValueError("Liste de textes attendue")
            elif champ == "anneesExperience":
                if type(valeur) is not int or valeur < 0:
                    raise ValueError("Nombre d'années invalide")
            elif not isinstance(valeur, str):
                raise ValueError("Texte attendu")
        for champ, valeur in modifications.items():
            setattr(self.profil if champ in profil else self, champ,
                    valeur.copy() if isinstance(valeur, list) else valeur)

    def evaluer(self, cible: "Utilisateur", note: int, commentaire: str) -> Evaluation:
        if cible.id == self.id:
            raise ValueError("Auto-évaluation impossible")
        avis = Evaluation(evaluateurId=self.id, utilisateurEvalueId=cible.id,
                          note=note, commentaire=commentaire)
        self.evaluationsEmises.append(avis)
        cible.evaluations.append(avis)
        return avis

    def demanderRelation(self, cible: "Utilisateur") -> Relation:
        if cible.id == self.id or cible.id in self.relations:
            raise ValueError("Relation invalide ou existante")
        lien = Relation(demandeurId=self.id, destinataireId=cible.id)
        self.relations[cible.id] = cible.relations[self.id] = lien
        return lien

    def envoyerMessage(self, destinataire: "Utilisateur", contenu: str) -> Message:
        lien = self.relations.get(destinataire.id)
        if lien and lien.statut == StatutRelation.BLOQUEE:
            raise ValueError("Relation bloquée")
        conversation = self.conversations.get(destinataire.id) or Conversation(
            participants=frozenset((self.id, destinataire.id))
        )
        message = conversation.envoyerMessage(contenu, expediteur=self.id)
        self.conversations[destinataire.id] = conversation
        destinataire.conversations[self.id] = conversation
        destinataire.notifications.append(
            Notification(type="MESSAGE", contenu=f"Nouveau message de {self.prenom} {self.nom}")
        )
        return message

    def consulterNotifications(self) -> list[Notification]:
        return self.notifications.copy()


Users = Utilisateur
