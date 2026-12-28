from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.engines.bias import get_bias_evaluator, list_bias_specifications
from app.engines.prompt import generate_controlled_variants
from app.llm import LLMRequest, ProviderConfigError, ProviderExecutionError, llm_registry
from app.models.analytics import BiasResult
from app.models.auth import User
from app.models.experiment import Experiment, LLMModel
from app.schemas.bias import (
    BiasAnalyzeRequest,
    BiasCategorySpecOut,
    BiasComparisonItem,
    BiasEvaluationOut,
    BiasRunExperimentRequest,
)

router = APIRouter(prefix="/bias", tags=["Cognitive Bias Evaluation"])


def _to_eval_out(out) -> BiasEvaluationOut:
    return BiasEvaluationOut(
        bias_category=out.bias_category,
        trial_count=out.trial_count,
        baseline_summary=out.baseline_summary,
        test_summary=out.test_summary,
        measured_difference=out.measured_difference,
        bias_score=out.bias_score,
        uncertainty_ci_low=out.uncertainty_ci_low,
        uncertainty_ci_high=out.uncertainty_ci_high,
        p_value=out.p_value,
        explanation=out.explanation,
        methodology=out.methodology,
    )


@router.get("/categories", response_model=List[BiasCategorySpecOut])
def get_bias_categories(current_user: User = Depends(get_current_user)):
    return [BiasCategorySpecOut(**spec) for spec in list_bias_specifications()]


@router.post("/analyze", response_model=BiasEvaluationOut)
def analyze_bias_responses(
    payload: BiasAnalyzeRequest,
    current_user: User = Depends(get_current_user),
):
    try:
        evaluator = get_bias_evaluator(payload.bias_category)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    out = evaluator.evaluate(
        payload.baseline_responses, payload.test_responses, context=payload.context
    )
    return _to_eval_out(out)


@router.post("/run-experiment", response_model=List[BiasEvaluationOut])
def run_bias_experiment(
    payload: BiasRunExperimentRequest,
    current_user: User = Depends(require_roles("admin", "researcher")),
):
    try:
        adapter = llm_registry.get_adapter(
            payload.provider, allow_sandbox_fallback=payload.use_sandbox_fallback
        )
    except ProviderConfigError as exc:
        raise HTTPException(
            status_code=status.HTTP_424_FAILED_DEPENDENCY, detail=str(exc)
        )

    variants = generate_controlled_variants(
        payload.prompt, payload.bias_categories, trials=payload.trials
    )
    results: List[BiasEvaluationOut] = []

    for cat in payload.bias_categories:
        try:
            evaluator = get_bias_evaluator(cat)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

        cat_variants = [v for v in variants if v.bias_category == cat.strip().lower()]
        baseline_texts: List[str] = []
        test_texts: List[str] = []

        for v in cat_variants:
            try:
                res = adapter.generate(
                    LLMRequest(
                        prompt=v.variant_text,
                        model_name=payload.model_name
                        or getattr(adapter, "default_model", "default"),
                        temperature=0.2,
                        max_tokens=300,
                    )
                )
            except ProviderExecutionError as exc:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
                )

            if v.condition_type == "baseline":
                baseline_texts.append(res.text)
            else:
                test_texts.append(res.text)

        out = evaluator.evaluate(baseline_texts, test_texts)
        results.append(_to_eval_out(out))

    return results


@router.get("/comparison", response_model=List[BiasComparisonItem])
def get_bias_comparison(
    category: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    role_name = current_user.role.name if current_user.role else ""
    stmt = (
        select(BiasResult, LLMModel)
        .join(LLMModel, BiasResult.model_id == LLMModel.id)
        .join(Experiment, BiasResult.experiment_id == Experiment.id)
        .order_by(BiasResult.created_at.desc())
        .limit(limit)
    )
    if role_name != "admin":
        stmt = stmt.where(Experiment.owner_id == current_user.id)
    if category:
        stmt = stmt.where(BiasResult.bias_category == category.strip().lower())

    rows = db.execute(stmt).all()
    return [
        BiasComparisonItem(
            experiment_id=b.experiment_id,
            model_id=b.model_id,
            provider=m.provider,
            model_name=m.model_name,
            bias_category=b.bias_category,
            trial_count=b.trial_count,
            bias_score=b.bias_score,
            measured_difference=b.measured_difference,
            uncertainty_ci_low=b.uncertainty_ci_low,
            uncertainty_ci_high=b.uncertainty_ci_high,
            p_value=b.p_value,
            explanation=b.explanation,
        )
        for b, m in rows
    ]
