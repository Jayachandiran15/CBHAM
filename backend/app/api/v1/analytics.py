from collections import defaultdict
from typing import Any, Dict, List

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.analytics import BiasResult, ExperimentMetric
from app.models.auth import User
from app.models.experiment import Experiment, LLMModel, Prompt, PromptVariant, Response
from app.models.verification import Claim, HallucinationResult

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview")
def get_analytics_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    role_name = current_user.role.name if current_user.role else ""
    exp_stmt = select(Experiment).order_by(Experiment.created_at.desc())
    if role_name != "admin":
        exp_stmt = exp_stmt.where(Experiment.owner_id == current_user.id)
    experiments = db.scalars(exp_stmt).all()
    exp_ids = [e.id for e in experiments]

    models_count = db.scalar(select(func.count(LLMModel.id))) or 0

    if not exp_ids:
        return {
            "total_experiments": 0,
            "completed_experiments": 0,
            "models_evaluated": models_count,
            "claims_analysed": 0,
            "supported_claims": 0,
            "contradicted_claims": 0,
            "insufficient_claims": 0,
            "unverifiable_claims": 0,
            "evidence_coverage": 0.0,
            "mean_bias_sensitivity": 0.0,
            "recent_experiments": [],
        }

    metrics = db.scalars(
        select(ExperimentMetric).where(
            ExperimentMetric.experiment_id.in_(exp_ids),
            ExperimentMetric.model_id.is_(None),
        )
    ).all()

    total_claims = sum(m.total_claims for m in metrics)
    supported = sum(m.supported_claims for m in metrics)
    contradicted = sum(m.contradicted_claims for m in metrics)
    insufficient = sum(m.insufficient_claims for m in metrics)
    unverifiable = sum(m.unverifiable_claims for m in metrics)
    verifiable = supported + contradicted + insufficient
    coverage = round((supported + contradicted) / verifiable, 4) if verifiable > 0 else 0.0
    mean_bias = (
        round(sum(m.bias_sensitivity for m in metrics) / len(metrics), 4)
        if metrics
        else 0.0
    )

    return {
        "total_experiments": len(experiments),
        "completed_experiments": sum(1 for e in experiments if e.status == "completed"),
        "models_evaluated": models_count,
        "claims_analysed": total_claims,
        "supported_claims": supported,
        "contradicted_claims": contradicted,
        "insufficient_claims": insufficient,
        "unverifiable_claims": unverifiable,
        "evidence_coverage": coverage,
        "mean_bias_sensitivity": mean_bias,
        "recent_experiments": [
            {
                "id": str(e.id),
                "title": e.title,
                "status": e.status,
                "progress": e.progress,
                "experiment_type": e.experiment_type,
                "created_at": e.created_at.isoformat(),
            }
            for e in experiments[:8]
        ],
    }


@router.get("/model-comparison")
def get_model_comparison(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    role_name = current_user.role.name if current_user.role else ""
    stmt = (
        select(ExperimentMetric, LLMModel)
        .join(LLMModel, ExperimentMetric.model_id == LLMModel.id)
        .join(Experiment, ExperimentMetric.experiment_id == Experiment.id)
    )
    resp_stmt = (
        select(Response)
        .join(PromptVariant, Response.prompt_variant_id == PromptVariant.id)
        .join(Prompt, PromptVariant.prompt_id == Prompt.id)
        .join(Experiment, Prompt.experiment_id == Experiment.id)
    )
    if role_name != "admin":
        stmt = stmt.where(Experiment.owner_id == current_user.id)
        resp_stmt = resp_stmt.where(Experiment.owner_id == current_user.id)

    rows = db.execute(stmt).all()

    grouped: Dict[str, List[ExperimentMetric]] = defaultdict(list)
    meta: Dict[str, LLMModel] = {}
    for met, model in rows:
        key = str(model.id)
        grouped[key].append(met)
        meta[key] = model

    resp_rows = db.scalars(resp_stmt).all()
    resp_by_model: Dict[str, List[Response]] = defaultdict(list)
    for r in resp_rows:
        resp_by_model[str(r.model_id)].append(r)

    out: List[Dict[str, Any]] = []
    for key, mets in grouped.items():
        m = meta[key]
        resps = resp_by_model.get(key, [])
        avg_latency = round(sum(r.latency_ms for r in resps) / len(resps), 2) if resps else 0.0
        total_tokens = sum(r.input_tokens + r.output_tokens for r in resps)
        out.append(
            {
                "model_id": key,
                "provider": m.provider,
                "model_name": m.model_name,
                "display_name": m.display_name,
                "evaluations": len(mets),
                "avg_factual_reliability": round(sum(x.factual_reliability for x in mets) / len(mets), 4),
                "avg_hallucination_rate": round(sum(x.hallucination_rate for x in mets) / len(mets), 4),
                "avg_evidence_coverage": round(sum(x.evidence_coverage for x in mets) / len(mets), 4),
                "avg_bias_sensitivity": round(sum(x.bias_sensitivity for x in mets) / len(mets), 4),
                "avg_latency_ms": avg_latency,
                "total_tokens": total_tokens,
            }
        )
    return out


@router.get("/bias-distribution")
def get_bias_distribution(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    role_name = current_user.role.name if current_user.role else ""
    stmt = select(BiasResult).join(Experiment, BiasResult.experiment_id == Experiment.id)
    if role_name != "admin":
        stmt = stmt.where(Experiment.owner_id == current_user.id)

    rows = db.scalars(stmt).all()
    grouped: Dict[str, List[BiasResult]] = defaultdict(list)
    for row in rows:
        grouped[row.bias_category].append(row)

    return [
        {
            "bias_category": cat,
            "sample_count": len(items),
            "avg_bias_score": round(sum(i.bias_score for i in items) / len(items), 4),
            "avg_measured_difference": round(
                sum(i.measured_difference for i in items) / len(items), 4
            ),
        }
        for cat, items in sorted(grouped.items())
    ]


@router.get("/hallucination-trends")
def get_hallucination_trends(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    role_name = current_user.role.name if current_user.role else ""
    stmt = (
        select(ExperimentMetric, Experiment)
        .join(Experiment, ExperimentMetric.experiment_id == Experiment.id)
        .where(ExperimentMetric.model_id.is_(None))
        .order_by(Experiment.created_at.asc())
    )
    if role_name != "admin":
        stmt = stmt.where(Experiment.owner_id == current_user.id)

    rows = db.execute(stmt).all()

    return [
        {
            "experiment_id": str(exp.id),
            "title": exp.title,
            "created_at": exp.created_at.isoformat(),
            "factual_reliability": met.factual_reliability,
            "hallucination_rate": met.hallucination_rate,
            "evidence_coverage": met.evidence_coverage,
            "bias_sensitivity": met.bias_sensitivity,
        }
        for met, exp in rows
    ]
