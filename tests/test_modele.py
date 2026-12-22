from datetime import date
from unittest import TestCase

from Classes.Enumerations import (
    StatutCandidature, StatutCompte, StatutFinancement, StatutPoste,
    StatutRelation, TypeFinancement,
)
from Classes.Financement.OffreFinancement import OffreFinancement
from Classes.Profil_Competences.Formation import Formation
from Classes.Projects_Equipes.Document import Document
from Classes.Projects_Equipes.PosteRecherche import PosteRecherche
from Classes.Projects_Equipes.Projet import Projet
from Classes.Utilisateurs.Etudiant import Etudiant
from Classes.Utilisateurs.Investisseur import Investisseur
from Classes.Utilisateurs.PorteurProjet import PorteurProjet


def compte(nom):
    return dict(nom=nom, prenom="Test", email=nom+"@example.org",
                motDePasse="mot-test", statutCompte=StatutCompte.ACTIF)


def etudiant(nom):
    return Etudiant(**compte(nom), universite="U", niveauEtude="L3",
                    domaine="Info", anneesExperience=1)


class Modele(TestCase):
    def setUp(self):
        self.porteur = PorteurProjet(**compte("a"), organisation="Org", poste="Chef")
        self.projet = Projet(titre="Site", description="Site web", domaine="Web",
                             budgetRequis=200, dateDebut=date.today(), dateFin=date.today())
        self.porteur.creerProjet(self.projet)
        self.projet.publier()

    def test_recrutement(self):
        poste = PosteRecherche(titre="Dev", description="API", typeContrat="CDI")
        self.projet.ajouterPoste(poste)
        e = etudiant("b")
        candidature = e.postuler(self.projet)
        self.assertIs(e.postuler(self.projet, poste=poste), candidature)
        autre = etudiant("c").postuler(self.projet)
        membre = candidature.accepter()
        self.assertIs(self.porteur.gererEquipe(self.projet)[e.id], membre)
        self.assertEqual(membre.candidatureId, candidature.id)
        self.assertEqual(poste.statut, StatutPoste.POURVU)
        self.assertEqual(autre.statut, StatutCandidature.REFUSEE)
        self.assertRaises(ValueError, autre.accepter)
        self.assertRaises(ValueError, candidature.refuser)

    def test_composition(self):
        autre = PorteurProjet(**compte("c"), organisation="Org", poste="Chef")
        self.assertRaises(ValueError, autre.creerProjet, self.projet)
        doc = Document(nom="test", type="pdf", url="/test.pdf")
        self.projet.ajouterDocument(doc)
        self.assertEqual(doc.projetId, self.projet.id)
        formation = Formation(diplome="L3", etablissement="U",
                              dateDebut=date.today(), dateFin=date.today())
        autre.profil.ajouterFormation(formation)
        self.assertRaises(ValueError, self.porteur.profil.ajouterFormation, formation)

    def test_financement(self):
        offre = OffreFinancement(titre="Don", type=TypeFinancement.DON, montant=150,
                                  conditions="", dateLimite=date.today())
        self.porteur.publierOffre(offre)
        i = Investisseur(**compte("i"), typeInvestisseur="Privé", budgetMax=100,
                         catalogue=self.porteur.projets)
        f = i.financerProjet(self.projet.id, offre, 90)
        self.assertIs(self.projet.financements[0], f)
        self.assertIs(offre.financements[0], f)
        self.assertRaises(ValueError, i.financerProjet, self.projet, offre, 11)
        self.assertEqual(len(i.financements), 1)
        f.statut = StatutFinancement.REFUSE
        i.financerProjet(self.projet, offre, 100)

    def test_reseau(self):
        a, b = self.porteur, etudiant("b")
        r = a.demanderRelation(b)
        self.assertRaises(ValueError, r.accepter, a.id)
        r.accepter(b.id)
        self.assertEqual(b.relations[a.id].statut, StatutRelation.ACCEPTEE)
        avis = b.evaluer(a, 5, "Bien")
        self.assertIs(a.evaluations[0], avis)
        msg = a.envoyerMessage(b, "Bonjour")
        conv = b.conversations[a.id]
        self.assertEqual(conv.participants, {a.id, b.id})
        self.assertEqual(msg.conversationId, conv.id)
        self.assertFalse(b.consulterNotifications()[0].lue)
        r.bloquer(b.id)
        self.assertRaises(ValueError, a.envoyerMessage, b, "Test")

    def test_connexion_et_profil(self):
        a = self.porteur
        self.assertNotEqual(a.motDePasse, "mot-test")
        self.assertTrue(a.seConnecter(a.email, "mot-test"))
        self.assertFalse(a.seConnecter(a.email, "erreur"))
        a.statutCompte = StatutCompte.BLOQUE
        self.assertFalse(a.seConnecter(a.email, "mot-test"))
        a.modifierProfil(titre="Chef", langues=["fr"])
        self.assertEqual(a.profil.titre, "Chef")
        self.assertRaises(ValueError, a.modifierProfil, statutCompte=StatutCompte.ACTIF)
