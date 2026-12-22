import os
from datetime import date, datetime, timezone
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pwdlib import PasswordHash
from sqlalchemy import select

from Classes.Enumerations import StatutCompte
from Schemas import Compte, CompteIn, Jeton
from Services import DB, create, require, t

router = APIRouter(tags=["Authentification"])
oauth = OAuth2PasswordBearer(tokenUrl="auth/token")
passwords = PasswordHash.recommended()
dummy = passwords.hash(os.urandom(32).hex())
roles = {"etudiant": t.etudiants, "porteur": t.porteurs, "investisseur": t.investisseurs}
users = t.utilisateurs
TTL = 1800


def secret():
    key = os.getenv("JWT_SECRET", "")
    require(len(key) >= 32, 503, "Configuration JWT manquante")
    return key


def unauthorized():
    raise HTTPException(401, "Identifiants ou jeton invalides", headers={"WWW-Authenticate": "Bearer"})


@router.post("/auth/register", status_code=201, response_model=Compte)
def inscription(data: CompteIn, db: DB):
    base = data.model_dump(include={"nom", "prenom"})
    base["email"] = data.email.casefold()
    user = create(db, users, **base, motDePasse=passwords.hash(data.motDePasse.get_secret_value()),
                  photoProfil="", bio="", localisation="", dateInscription=date.today(),
                  statutCompte=StatutCompte.ACTIF)
    details = data.model_dump(exclude={"nom", "prenom", "email", "motDePasse", "role"})
    create(db, roles[data.role], id=user["id"], **details)
    create(db, t.profils, utilisateurId=user["id"], titre="", resume="", langues=[], liens=[])
    return Compte(**base, id=user["id"], role=data.role)


@router.post("/auth/token", response_model=Jeton)
def connexion(db: DB, form: Annotated[OAuth2PasswordRequestForm, Depends()]):
    """Dans Swagger, renseignez votre adresse e-mail dans username."""
    row = db.execute(select(users).where(users.c.email == form.username.strip().casefold())).mappings().first()
    valid = passwords.verify(form.password, row["motDePasse"] if row else dummy)
    if not valid or not row or row["statutCompte"] != StatutCompte.ACTIF:
        unauthorized()
    now = int(datetime.now(timezone.utc).timestamp())
    token = jwt.encode({"sub": str(row["id"]), "iat": now, "exp": now + TTL},
                       secret(), algorithm="HS256")
    return Jeton(access_token=token, expires_in=TTL)


def current(db: DB, token: Annotated[str, Depends(oauth)]) -> Compte:
    try:
        claims = jwt.decode(token, secret(), algorithms=["HS256"],
                            options={"require": ["sub", "iat", "exp"]})
        uid = UUID(claims["sub"])
    except (jwt.InvalidTokenError, ValueError):
        unauthorized()
    cols = users.c
    row = db.execute(select(cols.id, cols.email, cols.nom, cols.prenom).where(
        cols.id == uid, cols.statutCompte == StatutCompte.ACTIF)).mappings().first()
    if row:
        for role, table in roles.items():
            if db.scalar(select(table.c.id).where(table.c.id == uid)):
                return Compte(**row, role=role)
    unauthorized()


User = Annotated[Compte, Depends(current)]


@router.get("/me")
def mon_compte(user: User, db: DB):
    table = roles[user.role]
    details = db.execute(select(table).where(table.c.id == user.id)).mappings().one()
    return {**user.model_dump(), **details}
