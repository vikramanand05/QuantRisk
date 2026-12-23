from alembic import context

from quantrisk.database.store import connect, metadata

with connect().connect() as conn:
    context.configure(connection=conn, target_metadata=metadata)
    with context.begin_transaction():
        context.run_migrations()
