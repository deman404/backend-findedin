from dataclasses import dataclass, field
from uuid import UUID, uuid4

from .CompetenceUtilisateur import CompetenceUtilisateur
from .Experience import Experience
from .Formation import Formation


@dataclass(kw_only=True)
class Profil:
    id: UUID = field(default_factory=uuid4)
    titre: str = ""
    resume: str = ""
    langues: list[str] = field(default_factory=list)
    liens: list[str] = field(default_factory=list)
    competences: list[CompetenceUtilisateur] = field(default_factory=list, init=False)
    experiences: list[Experience] = field(default_factory=list, init=False)
    formations: list[Formation] = field(default_factory=list, init=False)

    def ajouterExperience(self, experience: Experience) -> None:
        if experience.profilId not in (None, self.id):
            raise ValueError("Cet élément appartient déjà à un autre profil")
        if not any(item.id == experience.id for item in self.experiences):
            experience.profilId = self.id
            self.experiences.append(experience)

    def ajouterFormation(self, formation: Formation) -> None:
        if formation.profilId not in (None, self.id):
            raise ValueError("Cet élément appartient déjà à un autre profil")
        if not any(item.id == formation.id for item in self.formations):
            formation.profilId = self.id
            self.formations.append(formation)
