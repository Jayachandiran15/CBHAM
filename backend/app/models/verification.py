import uuid
from typing import Any, Dict, List, Optional
from sqlalchemy import Boolean, Float, ForeignKey, Index, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, JSONBType, UUIDTimestampMixin


class Claim(UUIDTimestampMixin, Base):
    __tablename__ = "claims"
    __table_args__ = (
        Index("ix_claims_response_type", "response_id", "claim_type"),
    )

    response_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("responses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    claim_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    claim_text: Mapped[str] = mapped_column(Text, nullable=False)
    claim_type: Mapped[str] = mapped_column(
        String(50), default="factual", nullable=False, index=True
    )
    is_opinion_or_prediction: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    entities: Mapped[List[str]] = mapped_column(JSONBType, default=list, nullable=False)
    dates: Mapped[List[str]] = mapped_column(JSONBType, default=list, nullable=False)
    numerical_values: Mapped[List[Dict[str, Any]]] = mapped_column(
        JSONBType, default=list, nullable=False
    )
    extraction_confidence: Mapped[float] = mapped_column(
        Float, default=1.0, nullable=False
    )

    response: Mapped["Response"] = relationship("Response", back_populates="claims")
    evidence_items: Mapped[List["Evidence"]] = relationship(
        "Evidence", back_populates="claim", cascade="all, delete-orphan"
    )
    hallucination_result: Mapped[Optional["HallucinationResult"]] = relationship(
        "HallucinationResult",
        back_populates="claim",
        uselist=False,
        cascade="all, delete-orphan",
    )
    annotations: Mapped[List["HumanAnnotation"]] = relationship(
        "HumanAnnotation", back_populates="claim", cascade="all, delete-orphan"
    )


class EvidenceSource(UUIDTimestampMixin, Base):
    __tablename__ = "evidence_sources"

    title: Mapped[str] = mapped_column(String(300), nullable=False)
    url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True, index=True)
    source_type: Mapped[str] = mapped_column(
        String(50), default="curated", nullable=False
    )
    domain: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    reliability_tier: Mapped[str] = mapped_column(
        String(32), default="verified_reference", nullable=False
    )
    source_metadata: Mapped[Dict[str, Any]] = mapped_column(
        JSONBType, default=dict, nullable=False
    )

    evidence_passages: Mapped[List["Evidence"]] = relationship(
        "Evidence", back_populates="source", cascade="all, delete-orphan"
    )


class Evidence(UUIDTimestampMixin, Base):
    __tablename__ = "evidence"

    claim_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("claims.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("evidence_sources.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    passage_text: Mapped[str] = mapped_column(Text, nullable=False)
    qdrant_point_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    retrieval_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    rerank_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    rank_position: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    passage_metadata: Mapped[Dict[str, Any]] = mapped_column(
        JSONBType, default=dict, nullable=False
    )

    claim: Mapped["Claim"] = relationship("Claim", back_populates="evidence_items")
    source: Mapped["EvidenceSource"] = relationship(
        "EvidenceSource", back_populates="evidence_passages"
    )


class HallucinationResult(UUIDTimestampMixin, Base):
    __tablename__ = "hallucination_results"

    claim_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("claims.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    verdict: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    entailment_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    contradiction_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    neutral_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    nli_model_name: Mapped[str] = mapped_column(
        String(120), default="cbham-nli-v1", nullable=False
    )
    details: Mapped[Dict[str, Any]] = mapped_column(
        JSONBType, default=dict, nullable=False
    )

    claim: Mapped["Claim"] = relationship(
        "Claim", back_populates="hallucination_result"
    )


class HumanAnnotation(UUIDTimestampMixin, Base):
    __tablename__ = "human_annotations"

    claim_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("claims.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    annotator_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    human_verdict: Mapped[str] = mapped_column(String(40), nullable=False)
    bias_flag: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    claim: Mapped["Claim"] = relationship("Claim", back_populates="annotations")
