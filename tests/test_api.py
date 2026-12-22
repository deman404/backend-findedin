import os
import secrets
from datetime import date
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from Config.database import get_db
from Config.schema import metadata
from Services import t
from Classes.Enumerations import StatutCompte
from main import app


class ApiTests(TestCase):
    """SQLite en mémoire uniquement, même si Config/.env cible MySQL."""

    def setUp(self):
        engine = create_engine("sqlite://", poolclass=StaticPool,
                               connect_args={"check_same_thread": False})
        event.listen(engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON"))
        metadata.create_all(engine)
        self.addCleanup(engine.dispose)
        self.engine = engine

        def session():
            with Session(engine) as db, db.begin():
                yield db

        env = patch.dict(os.environ, JWT_SECRET=secrets.token_hex(32))
        env.start()
        self.addCleanup(env.stop)
        app.dependency_overrides[get_db] = session
        self.addCleanup(app.dependency_overrides.pop, get_db)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.scenario()

    def call(self, method, url, status=200, token=None, **kwargs):
        headers = {"Authorization": "Bearer " + token} if token else {}
        r = self.client.request(method, url, headers=headers, **kwargs)
        self.assertEqual(r.status_code, status, f"{method} {url}: {r.status_code}")
        if r.content:
            return r.json()

    def scenario(self):
        self.password = secrets.token_hex(12)
        self.owner, self.a = self.account("porteur", organisation="Org", poste="Chef")
        self.student, self.b = self.account("etudiant", universite="U", domaine="Web", niveauEtude="L3")
        self.investor, self.c = self.account("investisseur", typeInvestisseur="Privé", budgetMax=150)
        self.today = date.today().isoformat()
        self.project = dict(titre="Projet", description="Site", domaine="Info", budgetRequis=300,
                            dateDebut=self.today, dateFin=self.today)

    def account(self, role, **fields):
        email = role+"@example.org"
        data = dict(role=role, email=email, motDePasse=self.password, nom="Nom", prenom="Prénom", **fields)
        user = self.call("POST", "/auth/register", 201, json=data)
        self.assertNotIn("motDePasse", user)
        token = self.call("POST", "/auth/token", data={"username": email, "password": self.password})
        return token["access_token"], user["id"]

    def test_auth(self):
        self.call("GET", "/me", 401)
        self.call("GET", "/me", 401, self.owner+"x")
        self.call("POST", "/auth/token", 401, data={"username": "porteur@example.org", "password": "bad"})
        self.assertEqual(self.call("GET", "/me", 200, self.owner)["id"], self.a)
        self.assertNotIn("motDePasse", self.call("GET", "/me", 200, self.student))
        self.call("POST", "/auth/register", 409, json=dict(
            email="porteur@example.org", motDePasse=self.password, role="porteur",
            organisation="Org", poste="Chef", prenom="A", nom="B"))
        self.assertEqual(self.client.get("/docs").status_code, 200)
        with self.engine.begin() as connection:
            connection.execute(t.utilisateurs.update().values(statutCompte=StatutCompte.BLOQUE))
        self.call("GET", "/me", 401, self.owner)

    def test_collections(self):
        pid = self.call("POST", "/projets", 201, self.owner, json=self.project)["id"]
        projet = "/projets/" + pid
        profil = "/utilisateurs/" + self.b
        dates = dict(dateDebut=self.today, dateFin=self.today)
        ressources = [
            (profil + "/experiences", self.student, dict(**dates, titre="Dev", entreprise="U", description="API")),
            (profil + "/formations", self.student, dict(**dates, diplome="L3", etablissement="U")),
            (projet + "/documents", self.owner, dict(nom="Fichier", type="pdf", url="/doc.pdf")),
            (projet + "/postes", self.owner, dict(titre="Stage", description="Web", typeContrat="Stage")),
            ("/offres", self.owner, dict(titre="Don", type="DON", dateLimite=self.today, montant=150)),
        ]
        for path, owner, body in ressources:
            item = self.call("POST", path, 201, owner, json=body)
            url = path + "/" + item["id"]
            self.assertTrue(self.call("GET", path, 200, owner))
            self.call("PUT", url, 403, self.investor, json=body)
            self.call("PUT", url, 200, owner, json=body)
            self.call("DELETE", url, 403, self.investor)
            self.call("DELETE", url, 204, owner)
            self.assertFalse(self.call("GET", path, 200, owner))

    def test_crud(self):
        self.call("POST", "/projets", 403, self.student, json=self.project)
        self.call("POST", "/projets", 422, self.owner, json={**self.project, "budgetRequis": -1})
        pid = self.call("POST", "/projets", 201, self.owner, json=self.project)["id"]
        path = "/projets/"+pid
        self.call("GET", path, 403, self.student)
        self.call("PUT", path, 403, self.investor, json=self.project)
        self.call("PUT", path, 200, self.owner, json={**self.project, "titre": "V2"})
        self.assertEqual(self.call("GET", path, 200, self.owner)["titre"], "V2")
        self.call("DELETE", path, 204, self.owner)
        self.call("GET", path, 404, self.owner)

    def test_workflow(self):
        pid = self.call("POST", "/projets", 201, self.owner, json=self.project)["id"]
        path = "/projets/"+pid
        poste = self.call("POST", path+"/postes", 201, self.owner,
                          json=dict(titre="Dev", description="API", typeContrat="CDI"))
        self.call("PATCH", path+"/statut?statut=OUVERT", 200, self.owner)
        url = "/postes/"+poste["id"]+"/candidatures"
        cand = self.call("POST", url, 201, self.student, json={})
        self.call("PUT", "/candidatures/"+cand["id"], 200, self.student, json={"message":"Test"})
        self.call("DELETE", "/candidatures/"+cand["id"], 204, self.student)
        cand = self.call("POST", url, 201, self.student, json={})
        self.call("POST", url, 409, self.student, json={})
        choix = "/candidatures/"+cand["id"]+"?decision=ACCEPTEE"
        self.call("PATCH", choix, 403, self.student)
        self.call("PATCH", choix, 200, self.owner)
        self.call("DELETE", "/candidatures/"+cand["id"], 409, self.student)
        self.assertEqual(self.call("GET", path+"/membres", 200, self.owner)[0]["utilisateurId"], self.b)
        offre = self.call("POST", "/offres", 201, self.owner, json=dict(
            titre="Offre", type="DON", dateLimite=self.today, montant=200))
        body = dict(offreId=offre["id"], montant=100)
        f = self.call("POST", path+"/financements", 201, self.investor, json=body)
        self.call("DELETE", "/offres/"+offre["id"], 409, self.owner)
        self.call("POST", path+"/financements", 409, self.investor, json=body)
        self.call("PATCH", "/financements/"+f["id"]+"?decision=VALIDE", 200, self.owner)
        self.assertEqual(len(self.call("GET", "/financements", 200, self.investor)), 1)

    def test_reseau(self):
        path = "/utilisateurs/"+self.b
        self.call("PUT", "/me/profil", 200, self.student, json=dict(titre="Test", langues=["fr"]))
        self.call("POST", "/me/competences", 201, self.student,
                  json=dict(nom="Python", categorie="Langage", niveau="AVANCE"))
        self.assertEqual(len(self.call("GET", path+"/profil", 200, self.owner)["competences"]), 1)
        invite = self.call("POST", path+"/relations", 201, self.owner)
        msg = self.call("POST", path+"/messages", 201, self.owner, json={"contenu": "Salut"})
        url = "/conversations/"+msg["conversationId"]+"/messages"
        self.call("GET", url, 404, self.investor)
        self.call("PATCH", "/messages/"+msg["id"]+"/lire", 404, self.investor)
        self.assertTrue(self.call("PATCH", "/messages/"+msg["id"]+"/lire", 200, self.student)["lu"])
        self.assertEqual(self.call("GET", url, 200, self.student)[0]["contenu"], "Salut")
        self.call("PATCH", "/relations/"+invite["id"]+"?decision=BLOQUEE", 200, self.student)
        self.call("POST", path+"/messages", 403, self.owner, json={"contenu": "Salut"})
