from alembic import context

from Config.database import get_engine
from Config.schema import metadata


def migrate(connection=None):
    options = {"connection": connection} if connection is not None else {
        "dialect_name": "mysql", "literal_binds": True
    }
    context.configure(target_metadata=metadata, compare_type=True, **options)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    migrate()
else:
    with get_engine().connect() as connection:
        migrate(connection)
