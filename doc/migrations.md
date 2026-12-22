# Migrations MySQL

Depuis la racine du projet, installez les dépendances dans le venv puis renseignez
les variables de Config/.env à partir de Config/.env.example. Utilisez un fichier
local non versionné. Les variables du processus sont prioritaires.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m Config.init_db
```

La deuxième commande crée la base si elle manque, puis applique les migrations
en attente. Elle exige le droit CREATE sur la base à créer et les droits DDL
nécessaires aux migrations. Elle conserve les données lors des appels suivants
sans nouvelle migration. FastAPI ne lance aucune migration au démarrage.

La révision 0001 crée 22 tables métier. Alembic suit la révision courante dans
alembic_version. Les sous-types partagent leur identifiant avec utilisateurs.
Les montants utilisent DECIMAL(19,2) et les UUID utilisent CHAR(32).

## Faire évoluer le modèle

1. Partez d'une base de développement à jour. Modifiez les dataclasses dans Classes.
2. Vérifiez Config/schema.py. Les champs scalaires des classes enregistrées y sont
   détectés automatiquement. Déclarez les nouvelles classes, associations, champs
   ignorés et contraintes explicitement. Les collections ne sont pas des colonnes
   sauf les listes de chaînes du profil, stockées en JSON.
3. Générez une révision, comme avec `dotnet ef migrations add`.

```powershell
.\.venv\Scripts\alembic.exe revision --autogenerate -m "ajout du champ ville"
```

Relisez upgrade et downgrade dans migrations/versions. Un renommage peut être
interprété comme une suppression suivie d'un ajout. Prévoyez la reprise des
données pour les nouvelles colonnes obligatoires. MySQL peut valider chaque
instruction DDL séparément. Sauvegardez les données avant tout changement risqué.

4. Appliquez la révision comme avec `dotnet ef database update`, puis vérifiez.

```powershell
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\alembic.exe current
.\.venv\Scripts\alembic.exe check
```

Pour afficher le SQL depuis une base vide sans connexion, utilisez
`alembic upgrade head --sql`. Sur une base de test, `alembic downgrade -1`
annule la dernière migration. Annuler 0001 supprime les tables et leurs données.

Le dictionnaire `Config.schema.tables` associe chaque classe à une table SQLAlchemy
Core. Les opérations métier en mémoire ne déclenchent pas de sauvegarde automatique.
