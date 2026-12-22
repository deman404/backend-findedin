from datetime import date
from uuid import UUID

from fastapi import APIRouter
from sqlalchemy import select

from Classes.Enumerations import StatutPoste, StatutProjet, StatutCompte
from Schemas import ProfilIn, ExperienceIn, FormationIn, DocumentIn, PosteIn, CompetenceIn
from Services import DB, create, one, require, t, update
from .auth import User, users
from .projets import projet

router = APIRouter()


def profil_id(db, user):
    return one(db, t.profils, t.profils.c.utilisateurId == user.id)["id"]


@router.get("/utilisateurs", tags=["Profils"])
def utilisateurs(user: User, db: DB):
    c = users.c
    return db.execute(select(c.id, c.nom, c.prenom, c.photoProfil).where(
        c.statutCompte == StatutCompte.ACTIF)).mappings().all()


@router.get("/utilisateurs/{uid}/profil", tags=["Profils"])
def profil(uid: UUID, user: User, db: DB):
    c = users.c
    row = db.execute(select(c.nom, c.prenom, c.photoProfil, c.bio, c.localisation, t.profils)
                     .join_from(users, t.profils).where(c.id == uid, c.statutCompte == StatutCompte.ACTIF)
                     ).mappings().first()
    require(row, 404, "Profil introuvable")
    lien = t.competences_utilisateurs
    skills = select(t.competences, lien.c.niveau).join(lien).where(lien.c.profilId == row["id"])
    return {**row, "competences": db.execute(skills).mappings().all()}


@router.put("/me/profil", tags=["Profils"])
def modifier_profil(data: ProfilIn, user: User, db: DB):
    commun = {"photoProfil", "bio", "localisation"}
    update(db, users, user.id, **data.model_dump(include=commun))
    update(db, t.profils, profil_id(db, user), **data.model_dump(exclude=commun))
    return profil(user.id, user, db)


@router.post("/me/competences", tags=["Profils"], status_code=201)
def ajouter_competence(data: CompetenceIn, user: User, db: DB):
    comp = t.competences
    skill = db.scalar(select(comp.c.id).where(comp.c.nom == data.nom, comp.c.categorie == data.categorie))
    if skill is None:
        skill = create(db, comp, nom=data.nom, categorie=data.categorie)["id"]
    return create(db, t.competences_utilisateurs, profilId=profil_id(db, user),
                  competenceId=skill, niveau=data.niveau)


@router.delete("/me/competences/{identifiant}", tags=["Profils"], status_code=204)
def retirer_competence(identifiant: UUID, user: User, db: DB):
    lien = t.competences_utilisateurs
    db.execute(lien.delete().where(lien.c.profilId == profil_id(db, user), lien.c.competenceId == identifiant))


def collection(path, table, schema, *, projet_lie=False):
    """Même CRUD pour les collections rattachées à un profil ou à un projet."""
    parent = table.c.projetId if projet_lie else table.c.profilId
    tag = "Projets" if projet_lie else "Profils"

    def scope(db, user, uid, write=False):
        if projet_lie:
            p = projet(db, user, uid, owner=write, lock=write)
            if write:
                require(p["statut"] in (StatutProjet.BROUILLON, StatutProjet.OUVERT),
                        409, "Projet non modifiable")
            return uid
        if write:
            require(user.id == uid)
        return one(db, t.profils, t.profils.c.utilisateurId == uid)["id"]

    def liste(uid: UUID, user: User, db: DB):
        return db.execute(select(table).where(parent == scope(db, user, uid))).mappings().all()

    def ajouter(uid: UUID, data: schema, user: User, db: DB):
        values = data.model_dump()
        values[parent.name] = scope(db, user, uid, True)
        if table is t.postes:
            values["statut"] = StatutPoste.OUVERT
        if table is t.documents:
            values["dateUpload"] = date.today()
        return create(db, table, **values)

    def verifier(db, user, uid, identifiant):
        owner_id = scope(db, user, uid, True)
        row = one(db, table, parent == owner_id, table.c.id == identifiant, lock=True)
        if table is t.postes:
            require(row["statut"] == StatutPoste.OUVERT, 409, "Poste fermé")

    def modifier(uid: UUID, identifiant: UUID, data: schema, user: User, db: DB):
        verifier(db, user, uid, identifiant)
        return update(db, table, identifiant, **data.model_dump())

    def supprimer(uid: UUID, identifiant: UUID, user: User, db: DB):
        verifier(db, user, uid, identifiant)
        db.execute(table.delete().where(table.c.id == identifiant))

    for method, handler, status in [("GET", liste, 200), ("POST", ajouter, 201),
                                    ("PUT", modifier, 200), ("DELETE", supprimer, 204)]:
        url = path + ("/{identifiant}" if method in ("PUT", "DELETE") else "")
        router.add_api_route(url, handler, methods=[method], status_code=status,
                             tags=[tag], name=f"{handler.__name__}_{table.name}")


collection("/utilisateurs/{uid}/experiences", t.experiences, ExperienceIn)
collection("/utilisateurs/{uid}/formations", t.formations, FormationIn)
collection("/projets/{uid}/postes", t.postes, PosteIn, projet_lie=True)
collection("/projets/{uid}/documents", t.documents, DocumentIn, projet_lie=True)
