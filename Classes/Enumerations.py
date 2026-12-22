from enum import Enum


class StatutCompte(str, Enum):
    ACTIF = "ACTIF"
    BLOQUE = "BLOQUE"
    EN_ATTENTE = "EN_ATTENTE"


class StatutProjet(str, Enum):
    BROUILLON = "BROUILLON"
    OUVERT = "OUVERT"
    EN_COURS = "EN_COURS"
    TERMINE = "TERMINE"
    ANNULE = "ANNULE"


class StatutMembre(str, Enum):
    ACTIF = "ACTIF"
    EN_ATTENTE = "EN_ATTENTE"
    EXCLU = "EXCLU"
    PARTI = "PARTI"


class StatutPoste(str, Enum):
    OUVERT = "OUVERT"
    POURVU = "POURVU"
    FERME = "FERME"


class StatutCandidature(str, Enum):
    EN_ATTENTE = "EN_ATTENTE"
    ACCEPTEE = "ACCEPTEE"
    REFUSEE = "REFUSEE"


class StatutOffre(str, Enum):
    OUVERTE = "OUVERTE"
    FERMEE = "FERMEE"


class StatutFinancement(str, Enum):
    EN_ATTENTE = "EN_ATTENTE"
    VALIDE = "VALIDE"
    REFUSE = "REFUSE"


class StatutRelation(str, Enum):
    EN_ATTENTE = "EN_ATTENTE"
    ACCEPTEE = "ACCEPTEE"
    BLOQUEE = "BLOQUEE"


class Niveau(str, Enum):
    DEBUTANT = "DEBUTANT"
    INTERMEDIAIRE = "INTERMEDIAIRE"
    AVANCE = "AVANCE"
    EXPERT = "EXPERT"


class TypeFinancement(str, Enum):
    DON = "DON"
    PRET = "PRET"
    INVESTISSEMENT = "INVESTISSEMENT"
    SUBVENTION = "SUBVENTION"
