from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter
from sqlalchemy import or_, select

from Classes.Enumerations import StatutProjet as Etat, StatutPoste, StatutCandidature, StatutMembre
from Schemas import ProjetIn, CandidatureIn
from Services import DB, create, notify, one, require, t, update
from .auth import User

router = APIRouter(tags=["Projets"])
projets = t.projets
postes = t.postes
candidatures = t.candidatures


def projet(db, user, projet_id, *, owner=False, lock=False):
    row = one(db, projets, projets.c.id == projet_id, lock=lock)
    if owner or row["statut"] == Etat.BROUILLON:
        require(row["porteurId"] == user.id)
    return row


@router.post("/projets", status_code=201)
def creer_projet(data: ProjetIn, user: User, db: DB):
    require(user.role == "porteur")
    return create(db, projets, **data.model_dump(), porteurId=user.id, statut=Etat.BROUILLON)


@router.get("/projets")
def liste_projets(user: User, db: DB, statut: Etat | None = None):
    query = select(projets).where(or_(projets.c.statut != Etat.BROUILLON, projets.c.porteurId == user.id))
    if statut:
        query = query.where(projets.c.statut == statut)
    return db.execute(query).mappings().all()


@router.get("/projets/{projet_id}")
def lire_projet(projet_id: UUID, user: User, db: DB):
    return projet(db, user, projet_id)


@router.put("/projets/{projet_id}")
def modifier_projet(projet_id: UUID, data: ProjetIn, user: User, db: DB):
    row = projet(db, user, projet_id, owner=True, lock=True)
    require(row["statut"] in (Etat.BROUILLON, Etat.OUVERT), 409, "Projet non modifiable")
    require(row["budgetRequis"] == data.budgetRequis or row["statut"] == Etat.BROUILLON,
            409, "Budget déjà publié")
    return update(db, projets, projet_id, **data.model_dump())


@router.patch("/projets/{projet_id}/statut")
def statut_projet(projet_id: UUID, statut: Etat, user: User, db: DB):
    row = projet(db, user, projet_id, owner=True, lock=True)
    transitions = {Etat.BROUILLON: {Etat.OUVERT, Etat.ANNULE},
                   Etat.OUVERT: {Etat.EN_COURS, Etat.TERMINE, Etat.ANNULE},
                   Etat.EN_COURS: {Etat.TERMINE, Etat.ANNULE}}
    require(statut in transitions.get(row["statut"], set()), 409, "Transition impossible")
    return update(db, projets, projet_id, statut=statut)


@router.delete("/projets/{projet_id}", status_code=204)
def supprimer_projet(projet_id: UUID, user: User, db: DB):
    row = projet(db, user, projet_id, owner=True, lock=True)
    require(row["statut"] == Etat.BROUILLON, 409, "Seul un brouillon peut être supprimé")
    db.execute(projets.delete().where(projets.c.id == projet_id))


@router.get("/projets/{projet_id}/membres")
def membres(projet_id: UUID, user: User, db: DB):
    projet(db, user, projet_id)
    return db.execute(select(t.membres).where(t.membres.c.projetId == projet_id)).mappings().all()


@router.post("/postes/{poste_id}/candidatures", status_code=201)
def postuler(poste_id: UUID, data: CandidatureIn, user: User, db: DB):
    require(user.role == "etudiant")
    cible = one(db, postes, postes.c.id == poste_id)
    p = projet(db, user, cible["projetId"], lock=True)
    poste = one(db, postes, postes.c.id == poste_id, lock=True)
    require(p["statut"] == Etat.OUVERT and poste["statut"] == StatutPoste.OUVERT,
            409, "Recrutement fermé")
    membre = db.scalar(select(t.membres.c.id).where(
        t.membres.c.utilisateurId == user.id, t.membres.c.projetId == p["id"]).with_for_update())
    require(not membre, 409, "Déjà membre")
    return create(db, candidatures, posteId=poste_id, etudiantId=user.id, message=data.message,
                  dateCandidature=date.today(), statut=StatutCandidature.EN_ATTENTE)


@router.get("/candidatures")
def liste_candidatures(user: User, db: DB):
    query = select(candidatures).select_from(candidatures.join(postes).join(projets)).where(
        or_(candidatures.c.etudiantId == user.id, projets.c.porteurId == user.id))
    return db.execute(query).mappings().all()


def modifiable(db, user, identifiant):
    demande = one(db, candidatures, candidatures.c.id == identifiant, lock=True)
    require(demande["etudiantId"] == user.id)
    require(demande["statut"] == StatutCandidature.EN_ATTENTE, 409, "Déjà traitée")


@router.put("/candidatures/{identifiant}")
def modifier_candidature(identifiant: UUID, data: CandidatureIn, user: User, db: DB):
    modifiable(db, user, identifiant)
    return update(db, candidatures, identifiant, message=data.message)


@router.delete("/candidatures/{identifiant}", status_code=204)
def retirer_candidature(identifiant: UUID, user: User, db: DB):
    modifiable(db, user, identifiant)
    db.execute(candidatures.delete().where(candidatures.c.id == identifiant))


@router.patch("/candidatures/{candidature_id}")
def traiter_candidature(candidature_id: UUID, decision: Literal["ACCEPTEE", "REFUSEE"], user: User, db: DB):
    cible = one(db, candidatures, candidatures.c.id == candidature_id)
    poste_id = cible["posteId"]
    p_id = one(db, postes, postes.c.id == poste_id)["projetId"]
    p = projet(db, user, p_id, owner=True, lock=True)
    poste = one(db, postes, postes.c.id == poste_id, lock=True)
    demande = one(db, candidatures, candidatures.c.id == candidature_id, lock=True)
    require(demande["statut"] == StatutCandidature.EN_ATTENTE, 409, "Déjà traitée")
    if decision == "ACCEPTEE":
        require(poste["statut"] == StatutPoste.OUVERT and p["statut"] == Etat.OUVERT,
                409, "Recrutement fermé")
        create(db, t.membres, projetId=p_id, utilisateurId=demande["etudiantId"],
               candidatureId=candidature_id, role=poste["titre"], dateAdhesion=date.today(),
               statut=StatutMembre.ACTIF)
        update(db, postes, poste_id, statut=StatutPoste.POURVU)
        db.execute(candidatures.update().where(
            candidatures.c.posteId == poste_id, candidatures.c.id != candidature_id,
            candidatures.c.statut == StatutCandidature.EN_ATTENTE).values(statut=StatutCandidature.REFUSEE))
    notify(db, demande["etudiantId"], "CANDIDATURE", decision)
    return update(db, candidatures, candidature_id, statut=decision)
