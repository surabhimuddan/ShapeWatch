from datetime import datetime, timezone
from sqlalchemy import ForeignKey, Index, JSON, UniqueConstraint, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def now():
    return datetime.now(timezone.utc).isoformat()


class Base(DeclarativeBase):
    pass


class Row(Base):
    __abstract__ = True
    id: Mapped[int] = mapped_column(primary_key=True)


class Seen:
    first_seen: Mapped[str] = mapped_column(default=now)
    last_seen: Mapped[str] = mapped_column(default=now)


class Project(Row):
    __tablename__ = "projects"
    name: Mapped[str] = mapped_column(unique=True)
    upstream_base_url: Mapped[str]
    created_at: Mapped[str] = mapped_column(default=now)


class Route(Row):
    __tablename__ = "route_templates"
    __table_args__ = (UniqueConstraint("project_id", "method", "template"),)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))
    method: Mapped[str]
    template: Mapped[str]


class Variant(Seen, Row):
    __tablename__ = "endpoint_variants"
    __table_args__ = (
        UniqueConstraint(
            "project_id", "method", "route_template", "status_code", "media_type"
        ),
    )
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))
    method: Mapped[str]
    route_template: Mapped[str]
    status_code: Mapped[int]
    media_type: Mapped[str]
    observation_count: Mapped[int] = mapped_column(default=0)


class Observation(Seen, Row):
    __tablename__ = "observations"
    __table_args__ = (UniqueConstraint("variant_id", "schema_hash"),)
    variant_id: Mapped[int] = mapped_column(ForeignKey("endpoint_variants.id"))
    schema_hash: Mapped[str]
    schema_json: Mapped[dict] = mapped_column(JSON)
    count: Mapped[int] = mapped_column(default=0)


class Baseline(Row):
    __tablename__ = "baselines"
    __table_args__ = (
        UniqueConstraint("variant_id", "version"),
        Index(
            "uq_live_baseline",
            "variant_id",
            "status",
            unique=True,
            sqlite_where=text("status IN ('candidate','active')"),
        ),
    )
    variant_id: Mapped[int] = mapped_column(ForeignKey("endpoint_variants.id"))
    version: Mapped[int]
    status: Mapped[str]
    schema_json: Mapped[dict] = mapped_column(JSON)
    sample_count: Mapped[int]
    created_at: Mapped[str] = mapped_column(default=now)
    approved_at: Mapped[str | None]


class Finding(Seen, Row):
    __tablename__ = "findings"
    __table_args__ = (UniqueConstraint("baseline_id", "fingerprint"),)
    variant_id: Mapped[int] = mapped_column(ForeignKey("endpoint_variants.id"))
    baseline_id: Mapped[int] = mapped_column(ForeignKey("baselines.id"))
    fingerprint: Mapped[str]
    category: Mapped[str]
    severity: Mapped[str]
    path_json: Mapped[list] = mapped_column(JSON)
    path_display: Mapped[str]
    previous_types: Mapped[list] = mapped_column(JSON)
    current_types: Mapped[list] = mapped_column(JSON)
    presence_before: Mapped[float]
    baseline_samples: Mapped[int]
    explanation: Mapped[str]
    suggestion: Mapped[str]
    confidence: Mapped[str]
    occurrences: Mapped[int]
    review_status: Mapped[str] = mapped_column(default="open")
