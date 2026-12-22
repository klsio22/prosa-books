"""Alembic environment: the connection comes from audiobooks.migrate (never from a config file)."""

from alembic import context

from audiobooks.models import Base

target_metadata = Base.metadata
connection = context.config.attributes["connection"]
context.configure(connection=connection, target_metadata=target_metadata)
with context.begin_transaction():
    context.run_migrations()
