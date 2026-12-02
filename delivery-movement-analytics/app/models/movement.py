import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class MovementSession(Base):
    __tablename__ = "movement_sessions"
    __table_args__ = (
        Index("ix_movement_sessions_driver_started", "delivery_man_id", "started_at"),
        Index("uq_movement_sessions_one_active_driver", "delivery_man_id", unique=True,
              postgresql_where=__import__("sqlalchemy").text("ended_at IS NULL")),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    delivery_man_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    delivery_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active")
    points: Mapped[list["MovementPoint"]] = relationship(back_populates="session", cascade="all, delete-orphan")


class MovementPoint(Base):
    __tablename__ = "movement_points"
    __table_args__ = (
        Index("ix_movement_points_session_captured", "session_id", "captured_at"),
        Index("ix_movement_points_driver_captured", "delivery_man_id", "captured_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("movement_sessions.id", ondelete="CASCADE"))
    delivery_man_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    delivery_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    accuracy_m: Mapped[float] = mapped_column(Float, nullable=False)
    speed_mps: Mapped[float | None] = mapped_column(Float, nullable=True)
    heading_deg: Mapped[float | None] = mapped_column(Float, nullable=True)
    session: Mapped[MovementSession] = relationship(back_populates="points")


class MovementAnalysis(Base):
    __tablename__ = "movement_analyses"
    __table_args__ = (Index("ix_movement_analyses_driver_created", "delivery_man_id", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    delivery_man_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    metrics: Mapped[dict] = mapped_column(JSONB, nullable=False)
    anomalies: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    route: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    insights: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
