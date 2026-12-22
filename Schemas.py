from datetime import date
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, StringConstraints, model_validator

from Classes.Enumerations import Niveau, TypeFinancement

Nom = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
Texte = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10000)]
Montant = Annotated[Decimal, Field(ge=0, max_digits=19, decimal_places=2, allow_inf_nan=False)]


class Entree(BaseModel):
    model_config = ConfigDict(extra="forbid", str_max_length=10000)


class Identite(Entree):
    nom: Nom
    prenom: Nom


class Inscription(Identite):
    email: EmailStr
    motDePasse: SecretStr = Field(min_length=10, max_length=256)


class EtudiantIn(Inscription):
    role: Literal["etudiant"]
    universite: Nom
    niveauEtude: Nom
    domaine: Nom
    anneesExperience: int = Field(default=0, ge=0, le=150)


class PorteurIn(Inscription):
    role: Literal["porteur"]
    organisation: Nom
    poste: Nom


class InvestisseurIn(Inscription):
    role: Literal["investisseur"]
    typeInvestisseur: Nom
    budgetMax: Montant


CompteIn = Annotated[EtudiantIn | PorteurIn | InvestisseurIn, Field(discriminator="role")]


class Compte(Identite):
    id: UUID
    email: EmailStr
    role: str


class Jeton(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class ProfilIn(Entree):
    titre: str = Field(default="", max_length=255)
    resume: str = ""
    langues: list[Nom] = Field(default_factory=list, max_length=50)
    liens: list[Nom] = Field(default_factory=list, max_length=50)
    bio: str = ""
    localisation: str = Field(default="", max_length=255)
    photoProfil: str = ""


class Periode(Entree):
    dateDebut: date
    dateFin: date

    @model_validator(mode="after")
    def dates_valides(self):
        if self.dateFin < self.dateDebut:
            raise ValueError("La date de fin précède la date de début")
        return self


class ProjetIn(Periode):
    titre: Nom
    description: Texte
    domaine: Nom
    budgetRequis: Montant


class ExperienceIn(Periode):
    titre: Nom
    entreprise: Nom
    description: Texte


class FormationIn(Periode):
    diplome: Nom
    etablissement: Nom


class CompetenceIn(Entree):
    nom: Nom
    categorie: Nom
    niveau: Niveau


class PosteIn(Entree):
    titre: Nom
    description: Texte
    typeContrat: Nom


class DocumentIn(Entree):
    nom: Nom
    type: Nom
    url: Texte


class CandidatureIn(Entree):
    message: str = ""


class OffreIn(Entree):
    titre: Nom
    type: TypeFinancement
    conditions: str = ""
    montant: Montant = Field(gt=0)
    dateLimite: date


class FinancementIn(Entree):
    offreId: UUID
    montant: Montant = Field(gt=0)
    contrepartie: str = ""


class MessageIn(Entree):
    contenu: Texte


class EvaluationIn(Entree):
    note: int = Field(ge=1, le=5)
    commentaire: str = ""
