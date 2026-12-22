from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter
from sqlalchemy import or_, select

from Classes.Enumerations import StatutCompte, StatutRelation as Etat
from Services import DB, create, notify, one, require, t, update
from Schemas import MessageIn, EvaluationIn
from .auth import User, users

router = APIRouter(tags=["Réseau"])
liens = t.relations
participants = t.participants


def paire(db, source, cible):
    require(source != cible, 422, "Destinataire invalide")
    ids = [source, cible]
    comptes = select(users.c.id).where(users.c.id.in_(ids), users.c.statutCompte == StatutCompte.ACTIF)
    require(len(db.scalars(comptes.order_by(users.c.id).with_for_update()).all()) == 2,
            404, "Compte introuvable")
    lien = db.execute(select(liens).where(liens.c.demandeurId.in_(ids),
                      liens.c.destinataireId.in_(ids)).with_for_update()).mappings().first()
    require(not lien or lien["statut"] != Etat.BLOQUEE)
    return lien


@router.post("/utilisateurs/{uid}/relations", status_code=201)
def inviter(uid: UUID, user: User, db: DB):
    require(not paire(db, user.id, uid), 409, "Relation existante")
    notify(db, uid, "RELATION", "Nouvelle invitation")
    return create(db, liens, demandeurId=user.id, destinataireId=uid,
                  statut=Etat.EN_ATTENTE, dateCreation=date.today())


@router.get("/relations")
def relations(user: User, db: DB):
    return db.execute(select(liens).where(or_(liens.c.demandeurId == user.id,
                      liens.c.destinataireId == user.id))).mappings().all()


@router.patch("/relations/{identifiant}")
def repondre(identifiant: UUID, decision: Literal["ACCEPTEE", "BLOQUEE"], user: User, db: DB):
    row = one(db, liens, liens.c.id == identifiant, lock=True)
    require(user.id in (row["demandeurId"], row["destinataireId"]))
    if decision == "ACCEPTEE":
        require(user.id == row["destinataireId"] and row["statut"] == Etat.EN_ATTENTE)
    return update(db, liens, identifiant, statut=decision)


@router.post("/utilisateurs/{uid}/evaluations", status_code=201)
def evaluer(uid: UUID, data: EvaluationIn, user: User, db: DB):
    paire(db, user.id, uid)
    return create(db, t.evaluations, **data.model_dump(), evaluateurId=user.id,
                  utilisateurEvalueId=uid, date=date.today())


@router.get("/utilisateurs/{uid}/evaluations")
def evaluations(uid: UUID, user: User, db: DB):
    return db.execute(select(t.evaluations).where(t.evaluations.c.utilisateurEvalueId == uid)).mappings().all()


@router.post("/utilisateurs/{uid}/messages", status_code=201)
def envoyer(uid: UUID, data: MessageIn, user: User, db: DB):
    paire(db, user.id, uid)
    autre = participants.alias()
    commun = select(participants.c.conversationId).join(
        autre, participants.c.conversationId == autre.c.conversationId).where(
        participants.c.utilisateurId == user.id, autre.c.utilisateurId == uid)
    conversation = db.scalar(commun.with_for_update())
    if not conversation:
        conversation = create(db, t.conversations, dateCreation=date.today())["id"]
        for membre in (user.id, uid):
            create(db, participants, conversationId=conversation, utilisateurId=membre)
    notify(db, uid, "MESSAGE", "Nouveau message")
    return create(db, t.messages, contenu=data.contenu, dateEnvoi=date.today(), lu=False,
                  conversationId=conversation, expediteur=user.id)


@router.get("/conversations")
def conversations(user: User, db: DB):
    query = select(t.conversations).join(participants).where(participants.c.utilisateurId == user.id)
    return db.execute(query).mappings().all()


@router.get("/conversations/{identifiant}/messages")
def messages(identifiant: UUID, user: User, db: DB):
    one(db, participants, participants.c.conversationId == identifiant, participants.c.utilisateurId == user.id)
    return db.execute(select(t.messages).where(t.messages.c.conversationId == identifiant)
                      .order_by(t.messages.c.dateEnvoi)).mappings().all()


@router.get("/notifications")
def notifications(user: User, db: DB):
    return db.execute(select(t.notifications).where(t.notifications.c.utilisateurId == user.id)).mappings().all()


@router.patch("/messages/{identifiant}/lire")
def lire_message(identifiant: UUID, user: User, db: DB):
    message = one(db, t.messages, t.messages.c.id == identifiant)
    one(db, participants, participants.c.conversationId == message["conversationId"],
        participants.c.utilisateurId == user.id)
    require(user.id != message["expediteur"])
    return update(db, t.messages, identifiant, lu=True)


@router.patch("/notifications/{identifiant}/lire")
def lire(identifiant: UUID, user: User, db: DB):
    one(db, t.notifications, t.notifications.c.id == identifiant, t.notifications.c.utilisateurId == user.id)
    return update(db, t.notifications, identifiant, lue=True)
