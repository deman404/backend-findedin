from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from Config.database import DatabaseConfigError, check_database

from Routes import auth, financements, profils, projets, reseau

app = FastAPI(title="Plateforme projets étudiants", version="1.0")
for module in (auth, profils, projets, financements, reseau):
    app.include_router(module.router)


@app.exception_handler(IntegrityError)
async def conflict(request: Request, exc: IntegrityError):
    return JSONResponse(status_code=409, content={"detail": "Doublon ou ressource encore liée"})


@app.exception_handler(RequestValidationError)
async def validation(request: Request, exc: RequestValidationError):
    # Ne pas renvoyer les valeurs saisies, notamment les mots de passe.
    errors = [{"loc": e["loc"], "type": e["type"], "msg": e["msg"]} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": errors})


@app.get("/health/db")
def database_health():
    try:
        if check_database():
            return {"status": "ok"}
    except (DatabaseConfigError, SQLAlchemyError):
        pass
    raise HTTPException(status_code=503, detail="MySQL indisponible")


@app.get("/")
def read_root():
    return {"Hello": "World"}

@app.get("/items/{item_id}")
def read_item(item_id: int, q: str | None = None):
    return {"item_id": item_id, "q": q}
