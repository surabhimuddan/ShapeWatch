from contextlib import contextmanager
from fastapi import HTTPException, Request
from sqlalchemy import URL, create_engine, event, select, text
from sqlalchemy.orm import Session
from .models import Base, Project, Route


@contextmanager
def transaction(engine, write=False):
    with Session(engine, expire_on_commit=False) as db, db.begin():
        if write:
            # Serialize read/merge/write sequences across all SQLite connections.
            db.execute(text("BEGIN IMMEDIATE"))
        yield db


def open_database(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        URL.create("sqlite", database=str(path)), connect_args={"timeout": 10}
    )

    @event.listens_for(engine, "connect")
    def foreign_keys(connection, record):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    with transaction(engine, True) as db:
        demo = db.scalar(select(Project).filter_by(name="demo"))
        if demo is None:
            demo = Project(name="demo", upstream_base_url="http://127.0.0.1:8001")
            db.add(demo)
            db.flush()
        for resource in ("users", "products", "orders"):
            key = dict(project_id=demo.id, method="GET", template=f"/{resource}/{{id}}")
            if not db.scalar(select(Route).filter_by(**key)):
                db.add(Route(**key))
    return engine


def required(db, model, id):
    row = db.get(model, id)
    if row is None:
        raise HTTPException(404, f"{model.__name__} not found.")
    return row


def fields(row):
    return {c.name: getattr(row, c.name) for c in row.__table__.columns}


def session(request: Request):
    with transaction(
        request.app.state.engine, request.method in {"POST", "DELETE", "PATCH"}
    ) as db:
        yield db
