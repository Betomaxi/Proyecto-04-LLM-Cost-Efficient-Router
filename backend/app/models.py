from datetime import datetime, timezone

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    created_at: Mapped[datetime] = mapped_column(default=utc_now)

    requests: Mapped[list["RequestHistory"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class AppSetting(Base):
    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    value: Mapped[str] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(default=utc_now, onupdate=utc_now)


class RequestHistory(Base):
    __tablename__ = "request_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    prompt: Mapped[str] = mapped_column(Text)
    response: Mapped[str] = mapped_column(Text, default="")
    requested_tier: Mapped[str] = mapped_column(String(16))
    routed_tier: Mapped[str] = mapped_column(String(16))
    effective_tier: Mapped[str] = mapped_column(String(16), default="")
    requested_provider: Mapped[str] = mapped_column(String(24))
    effective_provider: Mapped[str] = mapped_column(String(24), default="")
    model: Mapped[str] = mapped_column(String(160), default="")
    route_reason: Mapped[str] = mapped_column(Text, default="")
    fallback_used: Mapped[bool] = mapped_column(Boolean, default=False)
    fallback_reason: Mapped[str] = mapped_column(Text, default="")
    input_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    thought_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    thoughts: Mapped[str | None] = mapped_column(Text, nullable=True)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
    estimated_cost_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="completed")
    error_message: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(default=utc_now, index=True)

    user: Mapped[User] = relationship(back_populates="requests")


class BenchmarkRun(Base):
    __tablename__ = "benchmark_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    judge_provider: Mapped[str] = mapped_column(String(24))
    judge_model: Mapped[str] = mapped_column(String(160))
    total_cases: Mapped[int] = mapped_column(Integer, default=0)
    routing_accuracy: Mapped[float | None] = mapped_column(Float, nullable=True)
    started_at: Mapped[datetime] = mapped_column(default=utc_now)
    completed_at: Mapped[datetime | None] = mapped_column(nullable=True)

    results: Mapped[list["BenchmarkResult"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )


class BenchmarkResult(Base):
    __tablename__ = "benchmark_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("benchmark_runs.id", ondelete="CASCADE"), index=True)
    request_id: Mapped[int | None] = mapped_column(
        ForeignKey("request_history.id", ondelete="SET NULL"), nullable=True
    )
    case_name: Mapped[str] = mapped_column(String(120))
    expected_tier: Mapped[str] = mapped_column(String(16))
    routed_tier: Mapped[str] = mapped_column(String(16), default="")
    judge_provider: Mapped[str] = mapped_column(String(24))
    judge_model: Mapped[str] = mapped_column(String(160))
    judge_input_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    judge_output_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    judge_thought_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    judge_thoughts: Mapped[str | None] = mapped_column(Text, nullable=True)
    judge_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    judge_rationale: Mapped[str] = mapped_column(Text, default="")
    judge_error: Mapped[str] = mapped_column(Text, default="")
    judge_cost_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    judged_at: Mapped[datetime | None] = mapped_column(nullable=True)

    run: Mapped[BenchmarkRun] = relationship(back_populates="results")
