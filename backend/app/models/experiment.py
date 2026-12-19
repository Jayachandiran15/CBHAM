import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, JSONBType, UUIDTimestampMixin


class LLMModel(UUIDTimestampMixin, Base):
    __tablename__ = "models"
    __table_args__ = (
        UniqueConstraint("provider", "model_name", name="uq_models_provider_name"),
    )

    provider: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    model_name: Mapped[str] = mapped_column(String(120), nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    default_params: Mapped[Dict[str, Any]] = mapped_column(
        JSONBType, default=dict, nullable=False
    )
    cost_per_1k_input_tokens: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cost_per_1k_output_tokens: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    experiment_links: Mapped[List["ExperimentModel"]] = relationship(
        "ExperimentModel", back_populates="model", cascade="all, delete-orphan"
    )
    responses: Mapped[List["Response"]] = relationship(
        "Response", back_populates="model"
    )


class Experiment(UUIDTimestampMixin, Base):
    __tablename__ = "experiments"
    __table_args__ = (
        Index("ix_experiments_owner_status", "owner_id", "status"),
    )

    owner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    experiment_type: Mapped[str] = mapped_column(
        String(50), default="combined", nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(32), default="pending", nullable=False, index=True
    )
    progress: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    config: Mapped[Dict[str, Any]] = mapped_column(
        JSONBType, default=dict, nullable=False
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    owner: Mapped["User"] = relationship("User", back_populates="experiments")
    model_links: Mapped[List["ExperimentModel"]] = relationship(
        "ExperimentModel", back_populates="experiment", cascade="all, delete-orphan"
    )
    prompts: Mapped[List["Prompt"]] = relationship(
        "Prompt", back_populates="experiment", cascade="all, delete-orphan"
    )
    evaluation_runs: Mapped[List["EvaluationRun"]] = relationship(
        "EvaluationRun", back_populates="experiment", cascade="all, delete-orphan"
    )
    bias_results: Mapped[List["BiasResult"]] = relationship(
        "BiasResult", back_populates="experiment", cascade="all, delete-orphan"
    )
    metrics: Mapped[List["ExperimentMetric"]] = relationship(
        "ExperimentMetric", back_populates="experiment", cascade="all, delete-orphan"
    )
    reports: Mapped[List["Report"]] = relationship(
        "Report", back_populates="experiment", cascade="all, delete-orphan"
    )


class ExperimentModel(UUIDTimestampMixin, Base):
    __tablename__ = "experiment_models"
    __table_args__ = (
        UniqueConstraint(
            "experiment_id", "model_id", name="uq_experiment_models_exp_model"
        ),
    )

    experiment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("experiments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    model_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("models.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    generation_params: Mapped[Dict[str, Any]] = mapped_column(
        JSONBType, default=dict, nullable=False
    )

    experiment: Mapped["Experiment"] = relationship(
        "Experiment", back_populates="model_links"
    )
    model: Mapped["LLMModel"] = relationship(
        "LLMModel", back_populates="experiment_links"
    )


class EvaluationRun(UUIDTimestampMixin, Base):
    __tablename__ = "evaluation_runs"

    experiment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("experiments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    run_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    celery_task_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    summary: Mapped[Dict[str, Any]] = mapped_column(
        JSONBType, default=dict, nullable=False
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    experiment: Mapped["Experiment"] = relationship(
        "Experiment", back_populates="evaluation_runs"
    )
    responses: Mapped[List["Response"]] = relationship(
        "Response", back_populates="evaluation_run", cascade="all, delete-orphan"
    )


class Prompt(UUIDTimestampMixin, Base):
    __tablename__ = "prompts"

    experiment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("experiments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_text: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(80), default="factual", nullable=False)
    leading_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    assumptions: Mapped[List[str]] = mapped_column(
        JSONBType, default=list, nullable=False
    )
    analysis_metadata: Mapped[Dict[str, Any]] = mapped_column(
        JSONBType, default=dict, nullable=False
    )

    experiment: Mapped["Experiment"] = relationship(
        "Experiment", back_populates="prompts"
    )
    variants: Mapped[List["PromptVariant"]] = relationship(
        "PromptVariant", back_populates="prompt", cascade="all, delete-orphan"
    )


class PromptVariant(UUIDTimestampMixin, Base):
    __tablename__ = "prompt_variants"

    prompt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("prompts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    condition_type: Mapped[str] = mapped_column(
        String(50), default="baseline", nullable=False, index=True
    )
    bias_category: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True, index=True
    )
    variant_text: Mapped[str] = mapped_column(Text, nullable=False)
    trial_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    variant_metadata: Mapped[Dict[str, Any]] = mapped_column(
        JSONBType, default=dict, nullable=False
    )

    prompt: Mapped["Prompt"] = relationship("Prompt", back_populates="variants")
    responses: Mapped[List["Response"]] = relationship(
        "Response", back_populates="prompt_variant", cascade="all, delete-orphan"
    )


class Response(UUIDTimestampMixin, Base):
    __tablename__ = "responses"
    __table_args__ = (
        Index("ix_responses_variant_model", "prompt_variant_id", "model_id"),
    )

    evaluation_run_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("evaluation_runs.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    prompt_variant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("prompt_variants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    model_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("models.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_cost_usd: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="completed", nullable=False)
    provider_metadata: Mapped[Dict[str, Any]] = mapped_column(
        JSONBType, default=dict, nullable=False
    )

    evaluation_run: Mapped[Optional["EvaluationRun"]] = relationship(
        "EvaluationRun", back_populates="responses"
    )
    prompt_variant: Mapped["PromptVariant"] = relationship(
        "PromptVariant", back_populates="responses"
    )
    model: Mapped["LLMModel"] = relationship("LLMModel", back_populates="responses")
    claims: Mapped[List["Claim"]] = relationship(
        "Claim", back_populates="response", cascade="all, delete-orphan"
    )
