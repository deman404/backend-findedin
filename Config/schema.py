"""SQLAlchemy Core schema derived from domain dataclasses and explicit associations."""
from dataclasses import fields
from datetime import date
from enum import Enum
from uuid import UUID

import sqlalchemy as sa

from Classes.Candidature import Candidature
from Classes.Communication_Reseau.Conversation import Conversation
from Classes.Communication_Reseau.Evaluation import Evaluation
from Classes.Communication_Reseau.Message import Message
from Classes.Communication_Reseau.Notification import Notification
from Classes.Communication_Reseau.Relation import Relation
from Classes.Financement.Financement import Financement
from Classes.Financement.OffreFinancement import OffreFinancement
from Classes.Profil_Competences.Competence import Competence
from Classes.Profil_Competences.CompetenceUtilisateur import CompetenceUtilisateur
from Classes.Profil_Competences.Experience import Experience
from Classes.Profil_Competences.Formation import Formation
from Classes.Profil_Competences.Profil import Profil
from Classes.Projects_Equipes.Document import Document
from Classes.Projects_Equipes.MembreEquipe import MembreEquipe
from Classes.Projects_Equipes.PosteRecherche import PosteRecherche
from Classes.Projects_Equipes.Projet import Projet
from Classes.Utilisateurs.Etudiant import Etudiant
from Classes.Utilisateurs.Investisseur import Investisseur
from Classes.Utilisateurs.PorteurProjet import PorteurProjet
from Classes.Utilisateurs.Users import Utilisateur

metadata = sa.MetaData(naming_convention={
    "pk": "pk_%(table_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
})
tables = {}
options = dict(mysql_engine="InnoDB", mysql_charset="utf8mb4")


def column_type(field):
    kind = field.type
    if kind == str:
        if field.name in {"description", "contenu", "message", "commentaire", "bio",
                          "resume", "conditions", "url", "photoProfil", "contrepartie"}:
            return sa.Text()
        return sa.String(320 if field.name == "email" else 255)
    if isinstance(kind, type) and issubclass(kind, Enum):
        return sa.Enum(kind, validate_strings=True)
    return {UUID: sa.Uuid(), UUID | None: sa.Uuid(), date: sa.Date(), bool: sa.Boolean(),
            float: sa.Numeric(19, 2), int: sa.Integer(), list[str]: sa.JSON()}.get(kind)


def reference(name, target, *, primary=False, optional=False, cascade=False):
    fk = sa.ForeignKey(target + ".id", ondelete="CASCADE" if cascade else "RESTRICT")
    return sa.Column(name, sa.Uuid(), fk, primary_key=primary, nullable=optional)


def model(cls, name, *constraints, links=(), skip=()):
    # Joined inheritance: each subtype shares its primary key with Utilisateur.
    columns = list(links)
    if cls is not Utilisateur and issubclass(cls, Utilisateur):
        columns.insert(0, reference("id", "utilisateurs", primary=True, cascade=True))
    linked = {c.name for c in columns}
    for field in fields(cls):
        if field.name not in cls.__annotations__ or field.name in linked or field.name in skip:
            continue
        kind = column_type(field)
        if kind is None:
            raise TypeError(f"Mapping SQL manquant: {cls.__name__}.{field.name}")
        columns.append(sa.Column(field.name, kind, primary_key=field.name == "id", nullable=False))
    tables[cls] = sa.Table(name, metadata, *columns, *constraints, **options)


unique = sa.UniqueConstraint
model(Utilisateur, "utilisateurs", unique("email"),
      skip=("profil", "conversations", "notifications", "evaluations", "evaluationsEmises", "relations"))
model(Etudiant, "etudiants", skip=("candidatures",))
model(PorteurProjet, "porteurs", skip=("projets", "offres"))
model(Investisseur, "investisseurs", skip=("catalogue", "financements"))
model(Profil, "profils", unique("utilisateurId"),
      links=[reference("utilisateurId", "utilisateurs", cascade=True)],
      skip=("competences", "experiences", "formations"))
model(Competence, "competences")
model(CompetenceUtilisateur, "competences_utilisateurs", skip=("competence",), links=[
    reference("profilId", "profils", primary=True, cascade=True),
    reference("competenceId", "competences", primary=True)])
for cls, name in [(Formation, "formations"), (Experience, "experiences")]:
    model(cls, name, links=[reference("profilId", "profils", cascade=True)])

model(Projet, "projets", links=[reference("porteurId", "porteurs")],
      skip=("membres", "postes", "documents", "financements"))
model(Document, "documents", links=[reference("projetId", "projets", cascade=True)])
model(PosteRecherche, "postes", links=[reference("projetId", "projets", cascade=True)],
      skip=("candidatures",))
model(Candidature, "candidatures", unique("etudiantId", "posteId"),
      skip=("projet", "poste", "etudiant", "membreEquipe"),
      links=[reference("etudiantId", "etudiants"), reference("posteId", "postes")])
model(MembreEquipe, "membres", unique("projetId", "utilisateurId"), unique("candidatureId"),
      links=[reference("projetId", "projets", cascade=True),
             reference("utilisateurId", "utilisateurs"),
             reference("candidatureId", "candidatures", optional=True)])
model(OffreFinancement, "offres", links=[reference("porteurId", "porteurs")],
      skip=("financements",))
model(Financement, "financements", links=[reference("investisseurId", "investisseurs"),
      reference("projetId", "projets"), reference("offreId", "offres")])

model(Conversation, "conversations", skip=("messages", "participants"))
participants = sa.Table(
    "participants", metadata,
    reference("conversationId", "conversations", primary=True, cascade=True),
    reference("utilisateurId", "utilisateurs", primary=True, cascade=True), **options)
model(Message, "messages", sa.ForeignKeyConstraint(
    ["conversationId", "expediteur"], ["participants.conversationId", "participants.utilisateurId"],
    ondelete="CASCADE"))
model(Notification, "notifications", links=[reference("utilisateurId", "utilisateurs", cascade=True)])
model(Evaluation, "evaluations", links=[reference("evaluateurId", "utilisateurs"),
      reference("utilisateurEvalueId", "utilisateurs")])
model(Relation, "relations", unique("demandeurId", "destinataireId"),
      links=[reference("demandeurId", "utilisateurs"), reference("destinataireId", "utilisateurs")])
