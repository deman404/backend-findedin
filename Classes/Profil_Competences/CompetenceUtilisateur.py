from dataclasses import dataclass

from ..Enumerations import Niveau
from .Competence import Competence


@dataclass(kw_only=True)
class CompetenceUtilisateur:
    competence: Competence
    niveau: Niveau
