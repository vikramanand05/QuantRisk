import os
from datetime import UTC, datetime

from sqlalchemy import JSON, Column, MetaData, String, Table, create_engine, select
from sqlalchemy.pool import StaticPool

metadata = MetaData()
runs = Table(
    "experiments",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("kind", String(24), nullable=False),
    Column("created", String(40), nullable=False),
    Column("status", String(16), nullable=False),
    Column("config", JSON, nullable=False),
    Column("result", JSON),
)


def connect(url=None):
    url = url or os.getenv("DATABASE_URL", "sqlite:///artifacts/research.db")
    opts = (
        {"poolclass": StaticPool, "connect_args": {"check_same_thread": False}}
        if url == "sqlite://"
        else {}
    )
    return create_engine(url, pool_pre_ping=True, **opts)


class Store:
    def __init__(self, url=None):
        self.engine = connect(url)
        if self.engine.dialect.name == "sqlite":
            metadata.create_all(self.engine)

    def create(self, id, kind, config):
        with self.engine.begin() as c:
            c.execute(
                runs.insert().values(
                    id=id,
                    kind=kind,
                    created=datetime.now(UTC).isoformat(),
                    status="queued",
                    config=config,
                )
            )

    def update(self, id, status, result=None):
        with self.engine.begin() as c:
            c.execute(runs.update().where(runs.c.id == id).values(status=status, result=result))

    def get(self, id, kind=None):
        with self.engine.connect() as c:
            obj = c.execute(select(runs).where(runs.c.id == id)).mappings().first()
            return dict(obj) if obj and (not kind or obj["kind"] == kind) else None

    def models(self):
        with self.engine.connect() as c:
            return [
                dict(row)
                for row in c.execute(
                    select(runs.c.id, runs.c.created, runs.c.status)
                    .where(runs.c.kind == "model")
                    .order_by(runs.c.created.desc())
                    .limit(100)
                ).mappings()
            ]
