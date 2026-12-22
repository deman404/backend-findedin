from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter
from sqlalchemy import or_, select

from Classes.Enumerations import StatutFinancement as Etat, StatutOffre, StatutProjet
from Schemas import OffreIn, FinancementIn
from Services import DB, create, notify, one, require, t, update
from .auth import User
from .projets import projet

router = APIRouter(tags=["Financement"])
offres = t.offres
fonds = t.financements


@router.post("/offres", status_code=201)
def publier_offre(data: OffreIn, user: User, db: DB):
    require(user.role == "porteur")
    require(data.dateLimite >= date.today(), 422, "Offre expirée")
    return create(db, offres, **data.model_dump(), porteurId=user.id, statut=StatutOffre.OUVERTE)


@router.get("/offres")
def liste_offres(user: User, db: DB):
    return db.execute(select(offres)).mappings().all()


@router.get("/offres/{offre_id}")
def lire_offre(offre_id: UUID, user: User, db: DB):
    return one(db, offres, offres.c.id == offre_id)


def offre_modifiable(db, user, offre_id):
    offre = one(db, offres, offres.c.id == offre_id, lock=True)
    require(offre["porteurId"] == user.id)
    engagement = db.scalar(select(fonds.c.id).where(fonds.c.offreId == offre_id).with_for_update())
    require(not engagement and offre["statut"] == StatutOffre.OUVERTE,
            409, "Offre fermée ou déjà liée à un financement")


@router.put("/offres/{offre_id}")
def modifier_offre(offre_id: UUID, data: OffreIn, user: User, db: DB):
    offre_modifiable(db, user, offre_id)
    require(data.dateLimite >= date.today(), 422, "Offre expirée")
    return update(db, offres, offre_id, **data.model_dump())


@router.delete("/offres/{offre_id}", status_code=204)
def supprimer_offre(offre_id: UUID, user: User, db: DB):
    offre_modifiable(db, user, offre_id)
    db.execute(offres.delete().where(offres.c.id == offre_id))


@router.patch("/offres/{offre_id}/fermer")
def fermer_offre(offre_id: UUID, user: User, db: DB):
    offre = one(db, offres, offres.c.id == offre_id, lock=True)
    require(offre["porteurId"] == user.id)
    return update(db, offres, offre_id, statut=StatutOffre.FERMEE)


@router.post("/projets/{projet_id}/financements", status_code=201)
def financer(projet_id: UUID, data: FinancementIn, user: User, db: DB):
    """Enregistre un engagement sans transfert bancaire."""
    require(user.role == "investisseur")
    investisseur = one(db, t.investisseurs, t.investisseurs.c.id == user.id, lock=True)
    p = projet(db, user, projet_id, lock=True)
    offre = one(db, offres, offres.c.id == data.offreId, lock=True)
    require(p["statut"] == StatutProjet.OUVERT and offre["porteurId"] == p["porteurId"]
            and offre["statut"] == StatutOffre.OUVERTE and offre["dateLimite"] >= date.today(),
            409, "Projet ou offre indisponible")
    plafonds = [(fonds.c.investisseurId == user.id, investisseur["budgetMax"]),
                (fonds.c.projetId == projet_id, p["budgetRequis"]),
                (fonds.c.offreId == data.offreId, offre["montant"])]
    for filtre, plafond in plafonds:
        engagements = select(fonds.c.montant).where(filtre, fonds.c.statut != Etat.REFUSE).with_for_update()
        require(sum(db.scalars(engagements)) + data.montant <= plafond, 409, "Budget dépassé")
    return create(db, fonds, **data.model_dump(), projetId=projet_id, investisseurId=user.id,
                  dateFinancement=date.today(), statut=Etat.EN_ATTENTE)


@router.get("/financements")
def engagements(user: User, db: DB):
    query = select(fonds).join(t.projets).where(or_(
        fonds.c.investisseurId == user.id, t.projets.c.porteurId == user.id))
    return db.execute(query).mappings().all()


@router.patch("/financements/{identifiant}")
def decider(identifiant: UUID, decision: Literal["VALIDE", "REFUSE"], user: User, db: DB):
    ligne = one(db, fonds, fonds.c.id == identifiant, lock=True)
    projet(db, user, ligne["projetId"], owner=True)
    require(ligne["statut"] == Etat.EN_ATTENTE, 409, "Déjà traité")
    notify(db, ligne["investisseurId"], "FINANCEMENT", decision)
    return update(db, fonds, identifiant, statut=decision)
