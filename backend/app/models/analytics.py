import uuid
from typing import Any, Dict, Optional
from sqlalchemy import Float, ForeignKey, Index, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, JSONBType, UUIDTimestampMixin


class BiasResult(UUIDTimestampMixin, Base):
    __tablename__ = "bias_results"
    __table_args__ = (
        Index("ix_bias_results_exp_cat", "experiment_id", "bias_category"),
    )

    experiment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("experiments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    model_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("models.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    bias_category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    trial_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    baseline_summary: Mapped[Dict[str, Any]] = mapped_column(
        JSONBType, default=dict, nullable=False
    )
    test_summary: Mapped[Dict[str, Any]] = mapped_column(
        JSONBType, default=dict, nullable=False
    )
    measured_difference: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    bias_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    uncertainty_ci_low: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    uncertainty_ci_high: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    p_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    methodology: Mapped[Dict[str, Any]] = mapped_column(
        JSONBType, default=dict, nullable=False
    )

    experiment: Mapped["Experiment"] = relationship(
        "Experiment", back_populates="bias_results"
    )


class ExperimentMetric(UUIDTimestampMixin, Base):
    __tablename__ = "experiment_metrics"
    __table_args__ = (
        Index("ix_experiment_metrics_exp_model", "experiment_id", "model_id"),
    )

    experiment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("experiments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    model_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("models.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    factual_reliability: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    hallucination_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    evidence_coverage: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    bias_sensitivity: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    confidence_calibration: Mapped[float] = mapped_column(
        Float, default=0.0, nullable=False
    )
    total_claims: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    supported_claims: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    contradicted_claims: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    insufficient_claims: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    unverifiable_claims: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    formula_documentation: Mapped[Dict[str, Any]] = mapped_column(
        JSONBType, default=dict, nullable=False
    )

    experiment: Mapped["Experiment"] = relationship(
        "Experiment", back_populates="metrics"
    )


class Report(UUIDTimestampMixin, Base):
    __tablename__ = "reports"

    experiment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("experiments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    generated_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    report_format: Mapped[str] = mapped_column(String(16), default="pdf", nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    summary_snapshot: Mapped[Dict[str, Any]] = mapped_column(
        JSONBType, default=dict, nullable=False
    )

    experiment: Mapped["Experiment"] = relationship(
        "Experiment", back_populates="reports"
    )
