from io import StringIO
from pathlib import Path
from unittest import TestCase

from alembic import command
from alembic.config import Config

from Config.schema import metadata, tables
from Classes.Utilisateurs.Etudiant import Etudiant


class MigrationTests(TestCase):
    def test_mysql_offline(self):
        output = StringIO()
        config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"),
                        output_buffer=output)
        command.upgrade(config, "head", sql=True)
        sql = output.getvalue()
        for table in metadata.tables:
            self.assertIn(f"CREATE TABLE {table} (", sql)
        self.assertIn("ENGINE=InnoDB", sql)

    def test_inheritance_and_participants(self):
        self.assertTrue(tables[Etudiant].c.id.references(metadata.tables["utilisateurs"].c.id))
        self.assertEqual(set(metadata.tables["participants"].primary_key.columns.keys()),
                         {"conversationId", "utilisateurId"})
