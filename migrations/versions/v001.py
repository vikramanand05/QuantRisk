import sqlalchemy as sa
from alembic import op

revision = "v001"
down_revision = None


def upgrade():
    if "experiments" not in sa.inspect(op.get_bind()).get_table_names():
        op.create_table(
            "experiments",
            sa.Column("id", sa.String(32), primary_key=True),
            sa.Column("kind", sa.String(24), nullable=False),
            sa.Column("created", sa.String(40), nullable=False),
            sa.Column("status", sa.String(16), nullable=False),
            sa.Column("config", sa.JSON, nullable=False),
            sa.Column("result", sa.JSON),
        )


def downgrade():
    op.drop_table("experiments")
