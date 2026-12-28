from typing import Any, Dict, List
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, WebSocket, WebSocketDisconnect, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, record_audit_log, require_roles
from app.db.session import get_db
from app.engines.prompt import analyze_prompt
from app.llm import ProviderConfigError
from app.models.analytics import BiasResult, ExperimentMetric
from app.models.auth import User
from app.models.experiment import (
    Experiment,
    ExperimentModel,
    LLMModel,
    Prompt,
    PromptVariant,
    Response,
)
from app.models.verification import Claim, Evidence, HallucinationResult
from app.schemas.experiments import (
    ExperimentCreateRequest,
    ExperimentDetailOut,
    ExperimentMetricOut,
    ExperimentOut,
    ExperimentRunRequest,
    ExperimentStatusOut,
)
from app.services.experiment_runner import execute_experiment_sync
from app.workers.ws_manager import ws_manager

router = APIRouter(tags=["Experiments"])


def _to_exp_out(exp: Experiment) -> ExperimentOut:
    return ExperimentOut(
        id=exp.id,
        owner_id=exp.owner_id,
        title=exp.title,
        description=exp.description,
        experiment_type=exp.experiment_type,
        status=exp.status,
        progress=exp.progress,
        config=exp.config or {},
        created_at=exp.created_at,
        started_at=exp.started_at,
        completed_at=exp.completed_at,
        error_message=exp.error_message,
    )


def _check_experiment_access(exp: Experiment, user: User) -> None:
    role_name = user.role.name if user.role else ""
    if exp.owner_id != user.id and role_name != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this experiment.",
        )


@router.post(
    "/experiments",
    response_model=ExperimentOut,
    status_code=status.HTTP_201_CREATED,
)
def create_experiment(
    payload: ExperimentCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "researcher")),
):
    models = db.scalars(
        select(LLMModel).where(LLMModel.id.in_(payload.model_ids))
    ).all()
    if len(models) != len(set(payload.model_ids)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="One or more model_ids do not exist.",
        )

    exp = Experiment(
        owner_id=current_user.id,
        title=payload.title.strip(),
        description=payload.description,
        experiment_type=payload.experiment_type,
        status="pending",
        progress=0.0,
        config={
            "bias_categories": payload.bias_categories,
            "trials": payload.trials,
            "temperature": payload.temperature,
            "max_tokens": payload.max_tokens,
        },
    )
    db.add(exp)
    db.flush()

    for model in models:
        db.add(
            ExperimentModel(
                experiment_id=exp.id,
                model_id=model.id,
                generation_params={
                    "temperature": payload.temperature,
                    "max_tokens": payload.max_tokens,
                },
            )
        )

    for raw_prompt in payload.prompts:
        analysis = analyze_prompt(raw_prompt)
        db.add(
            Prompt(
                experiment_id=exp.id,
                raw_text=raw_prompt,
                normalized_text=analysis.normalized_text,
                category=analysis.category,
                leading_score=analysis.leading_score,
                assumptions=analysis.assumptions,
                analysis_metadata=analysis.metadata,
            )
        )

    db.flush()
    record_audit_log(
        db,
        action="experiment.create",
        resource_type="experiment",
        resource_id=str(exp.id),
        user_id=current_user.id,
        request=request,
        details={"title": exp.title},
    )
    return _to_exp_out(exp)


@router.get("/experiments", response_model=List[ExperimentOut])
def list_experiments(
    skip: int = Query(0, ge=0),
    limit: int = Query(25, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    role_name = current_user.role.name if current_user.role else ""
    stmt = select(Experiment).order_by(Experiment.created_at.desc()).offset(skip).limit(limit)
    if role_name != "admin":
        stmt = stmt.where(Experiment.owner_id == current_user.id)
    exps = db.scalars(stmt).all()
    return [_to_exp_out(e) for e in exps]


@router.get("/experiments/{experiment_id}", response_model=ExperimentDetailOut)
def get_experiment_detail(
    experiment_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    exp = db.execute(
        select(Experiment)
        .options(
            joinedload(Experiment.model_links).joinedload(ExperimentModel.model),
            joinedload(Experiment.prompts),
            joinedload(Experiment.bias_results),
            joinedload(Experiment.metrics),
        )
        .where(Experiment.id == experiment_id)
    ).unique().scalar_one_or_none()
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found.")
    _check_experiment_access(exp, current_user)

    model_map = {link.model.id: link.model for link in exp.model_links if link.model}
    prompt_ids = [p.id for p in exp.prompts]
    variants = (
        db.scalars(select(PromptVariant).where(PromptVariant.prompt_id.in_(prompt_ids))).all()
        if prompt_ids
        else []
    )
    variant_map = {v.id: v for v in variants}

    responses = (
        db.scalars(
            select(Response).where(Response.prompt_variant_id.in_(list(variant_map.keys())))
        ).all()
        if variant_map
        else []
    )
    resp_ids = [r.id for r in responses]
    claims = (
        db.scalars(
            select(Claim)
            .options(
                joinedload(Claim.hallucination_result),
                joinedload(Claim.evidence_items).joinedload(Evidence.source),
            )
            .where(Claim.response_id.in_(resp_ids))
        ).unique().all()
        if resp_ids
        else []
    )

    resp_out: List[Dict[str, Any]] = []
    for r in responses:
        m = model_map.get(r.model_id)
        v = variant_map.get(r.prompt_variant_id)
        resp_out.append(
            {
                "id": str(r.id),
                "model_id": str(r.model_id),
                "provider": m.provider if m else None,
                "model_name": m.model_name if m else None,
                "condition_type": v.condition_type if v else None,
                "bias_category": v.bias_category if v else None,
                "raw_text": r.raw_text,
                "latency_ms": r.latency_ms,
                "input_tokens": r.input_tokens,
                "output_tokens": r.output_tokens,
                "estimated_cost_usd": r.estimated_cost_usd,
                "is_sandbox": bool((r.provider_metadata or {}).get("is_sandbox")),
            }
        )

    claims_out: List[Dict[str, Any]] = []
    for c in claims:
        hr = c.hallucination_result
        claims_out.append(
            {
                "id": str(c.id),
                "response_id": str(c.response_id),
                "claim_text": c.claim_text,
                "claim_type": c.claim_type,
                "is_opinion_or_prediction": c.is_opinion_or_prediction,
                "entities": c.entities,
                "dates": c.dates,
                "numerical_values": c.numerical_values,
                "verdict": hr.verdict if hr else None,
                "confidence": hr.confidence if hr else None,
                "explanation": hr.explanation if hr else None,
                "evidence": [
                    {
                        "title": ev.source.title if ev.source else "Source",
                        "url": ev.source.url if ev.source else None,
                        "passage_text": ev.passage_text,
                        "rerank_score": ev.rerank_score,
                    }
                    for ev in c.evidence_items
                ],
            }
        )

    metrics_out = []
    for met in exp.metrics:
        m = model_map.get(met.model_id) if met.model_id else None
        metrics_out.append(
            ExperimentMetricOut(
                model_id=met.model_id,
                model_name=m.model_name if m else "ALL_MODELS",
                provider=m.provider if m else "aggregate",
                factual_reliability=met.factual_reliability,
                hallucination_rate=met.hallucination_rate,
                evidence_coverage=met.evidence_coverage,
                bias_sensitivity=met.bias_sensitivity,
                confidence_calibration=met.confidence_calibration,
                total_claims=met.total_claims,
                supported_claims=met.supported_claims,
                contradicted_claims=met.contradicted_claims,
                insufficient_claims=met.insufficient_claims,
                unverifiable_claims=met.unverifiable_claims,
                formula_documentation=met.formula_documentation or {},
            )
        )

    return ExperimentDetailOut(
        **_to_exp_out(exp).model_dump(),
        models=[
            {
                "id": str(m.id),
                "provider": m.provider,
                "model_name": m.model_name,
                "display_name": m.display_name,
            }
            for m in model_map.values()
        ],
        prompts=[
            {
                "id": str(p.id),
                "raw_text": p.raw_text,
                "category": p.category,
                "leading_score": p.leading_score,
                "assumptions": p.assumptions,
            }
            for p in exp.prompts
        ],
        responses=resp_out,
        claims=claims_out,
        bias_results=[
            {
                "id": str(b.id),
                "model_id": str(b.model_id),
                "bias_category": b.bias_category,
                "trial_count": b.trial_count,
                "measured_difference": b.measured_difference,
                "bias_score": b.bias_score,
                "uncertainty_ci_low": b.uncertainty_ci_low,
                "uncertainty_ci_high": b.uncertainty_ci_high,
                "p_value": b.p_value,
                "explanation": b.explanation,
                "baseline_summary": b.baseline_summary,
                "test_summary": b.test_summary,
            }
            for b in exp.bias_results
        ],
        metrics=metrics_out,
    )


@router.post("/experiments/{experiment_id}/run", response_model=ExperimentStatusOut)
async def run_experiment(
    experiment_id: uuid.UUID,
    payload: ExperimentRunRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "researcher")),
):
    exp = db.scalar(select(Experiment).where(Experiment.id == experiment_id))
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found.")
    _check_experiment_access(exp, current_user)

    try:
        completed_exp = execute_experiment_sync(
            db,
            experiment_id=exp.id,
            use_sandbox_fallback=payload.use_sandbox_fallback,
        )
    except ProviderConfigError as exc:
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_424_FAILED_DEPENDENCY, detail=str(exc)
        )
    except Exception as exc:
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)
        )

    await ws_manager.broadcast(
        str(completed_exp.id),
        {
            "experiment_id": str(completed_exp.id),
            "status": completed_exp.status,
            "progress": completed_exp.progress,
        },
    )
    record_audit_log(
        db,
        action="experiment.run",
        resource_type="experiment",
        resource_id=str(completed_exp.id),
        user_id=current_user.id,
        request=request,
        details={"status": completed_exp.status},
    )
    return ExperimentStatusOut(
        id=completed_exp.id,
        status=completed_exp.status,
        progress=completed_exp.progress,
        started_at=completed_exp.started_at,
        completed_at=completed_exp.completed_at,
        error_message=completed_exp.error_message,
    )


@router.get("/experiments/{experiment_id}/status", response_model=ExperimentStatusOut)
def get_experiment_status(
    experiment_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    exp = db.scalar(select(Experiment).where(Experiment.id == experiment_id))
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found.")
    _check_experiment_access(exp, current_user)
    return ExperimentStatusOut(
        id=exp.id,
        status=exp.status,
        progress=exp.progress,
        started_at=exp.started_at,
        completed_at=exp.completed_at,
        error_message=exp.error_message,
    )


@router.websocket("/ws/experiments/{experiment_id}")
async def experiment_progress_ws(websocket: WebSocket, experiment_id: str):
    await ws_manager.connect(experiment_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(experiment_id, websocket)
