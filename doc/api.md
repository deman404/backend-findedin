# Utiliser l’API en local

Depuis la racine du projet sous PowerShell, lancez le serveur.

```powershell
.\.venv\Scripts\python.exe -m fastapi dev main.py
```

Sur une nouvelle installation, créez le venv, installez requirements.txt et renseignez Config/.env selon Config/.env.example. Donnez à JWT_SECRET une valeur aléatoire privée d’au moins 32 octets. Utilisez une clé différente pour chaque environnement. Suivez [les migrations](migrations.md) avant de lancer FastAPI.

## Premier parcours dans Swagger

1. Ouvrez [Swagger UI](http://127.0.0.1:8000/docs). Vérifiez que GET /health/db renvoie 200.
2. Dans POST /auth/register, sélectionnez **Try it out** et utilisez un compte de test. Remplacez le mot de passe avant l’envoi.

```json
{
  "role": "porteur",
  "email": "porteur@example.org",
  "motDePasse": "Remplacer-ce-mot-de-passe",
  "nom": "Martin",
  "prenom": "Camille",
  "organisation": "Atelier",
  "poste": "Responsable"
}
```

3. Cliquez sur **Authorize**. Mettez l’adresse e-mail dans **username** et le mot de passe dans **password**. Laissez les champs client vides. Le jeton dure 30 minutes.
4. Exécutez GET /me puis POST /projets.

```json
{
  "titre": "Annuaire des associations",
  "description": "Créer une API de recherche par quartier.",
  "domaine": "Web",
  "budgetRequis": 1500,
  "dateDebut": "2027-01-01",
  "dateFin": "2027-06-30"
}
```

5. Copiez l’id renvoyé. Pour POST /projets/{uid}/postes, uid est l’identifiant du projet. Renseignez titre, description et typeContrat. Gardez l’identifiant du poste. Publiez le projet via PATCH /projets/{projet_id}/statut avec OUVERT.
6. Enregistrez un deuxième compte avec role etudiant. Remplacez organisation et poste par universite, niveauEtude et domaine. Dans **Authorize**, déconnectez le porteur et connectez l’étudiant. Envoyez une candidature avec POST /postes/{poste_id}/candidatures.
7. Reconnectez le porteur, consultez GET /candidatures, puis utilisez PATCH /candidatures/{candidature_id} avec ACCEPTEE. Vérifiez GET /projets/{projet_id}/membres.

## Droits et comportement

- Les inscriptions créent un compte actif, son rôle et son profil. Le rôle est choisi lors de l’inscription. L’API n’effectue aucune vérification d’identité ou d’e-mail.
- Le titulaire modifie son profil et ses collections. Les autres comptes actifs peuvent lire les profils. PUT remplace les champs du formulaire.
- Seul le porteur propriétaire peut modifier un projet et traiter ses candidatures. La suppression physique d’un projet est réservée aux brouillons. Une offre avec engagement est conservée.
- Un investisseur utilise role investisseur, typeInvestisseur et budgetMax. Le porteur publie une offre. L’investisseur enregistre un engagement sur un projet ouvert du même porteur. Aucun paiement n’est exécuté.
- Les messages sont accessibles aux participants. Les évaluations utilisent une note de 1 à 5.
- Une requête HTTP utilise une transaction SQL. Les classes métier utilisées seules en dehors de l’API restent en mémoire.

## Tests automatisés

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Les tests API remplacent la session MySQL par une base SQLite en mémoire. Les essais manuels dans Swagger utilisent la base configurée dans Config/.env et enregistrent réellement les modifications.
