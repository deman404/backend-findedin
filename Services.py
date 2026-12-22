"""Opérations SQL communes. Chaque requête HTTP utilise une seule transaction."""
from datetime import date
from types import SimpleNamespace
from typing import Annotated
from uuid import uuid4

from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from Config.database import get_db
from Config.schema import metadata

DB = Annotated[Session, Depends(get_db, scope="function")]

t = SimpleNamespace(**metadata.tables)


def require(condition, code=403, detail="Accès interdit"):
    if not condition:
        raise HTTPException(code, detail)


def one(db, table, *filters, lock=False):
    query = select(table).where(*filters)
    if lock:
        query = query.with_for_update()
    row = db.execute(query).mappings().first()
    require(row is not None, 404, "Ressource introuvable")
    return dict(row)


def create(db, table, **values):
    if "id" in table.c:
        values.setdefault("id", uuid4())
    db.execute(table.insert().values(**values))
    return values


def update(db, table, identifiant, **values):
    db.execute(table.update().where(table.c.id == identifiant).values(**values))
    return one(db, table, table.c.id == identifiant)


def notify(db, user_id, category, content):
    create(db, t.notifications, utilisateurId=user_id, type=category,
           contenu=content, date=date.today(), lue=False)
