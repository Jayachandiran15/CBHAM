from concurrent.futures import ThreadPoolExecutor
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.init_db import seed_reference_data
from app.db.session import get_db
from app.llm.base import LLMRequest, ProviderConfigError, ProviderExecutionError
from app.llm.registry import llm_registry
from app.models.auth import User
from app.models.experiment import LLMModel
from app.schemas.llm import (
    LLMCompareItem,
    LLMCompareRequest,
    LLMCompareResponse,
    LLMGenerateRequest,
    LLMGenerateResponse,
    ModelOut,
    TestConnectionRequest,
    TestConnectionResponse,
)

router = APIRouter(tags=["Models & LLM Orchestration"])


@router.get("/models", response_model=list[ModelOut])
def list_models(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    models = db.scalars(select(LLMModel).order_by(LLMModel.provider, LLMModel.display_name)).all()
    if not models:
        seed_reference_data(db)
        models = db.scalars(select(LLMModel).order_by(LLMModel.provider, LLMModel.display_name)).all()

    status_map = llm_registry.status_map()
    return [
        ModelOut(
            id=m.id,
            provider=m.provider,
            model_name=m.model_name,
            display_name=m.display_name,
            is_enabled=m.is_enabled,
            configured=status_map.get(m.provider.lower(), False),
            default_params=m.default_params or {},
            cost_per_1k_input_tokens=m.cost_per_1k_input_tokens,
            cost_per_1k_output_tokens=m.cost_per_1k_output_tokens,
        )
        for m in models
    ]


@router.post("/models/test-connection", response_model=TestConnectionResponse)
def test_model_connection(
    payload: TestConnectionRequest,
    current_user: User = Depends(require_roles("admin", "researcher")),
):
    try:
        adapter = llm_registry.get_adapter(payload.provider, allow_sandbox_fallback=False)
    except ProviderConfigError as exc:
        return TestConnectionResponse(
            provider=payload.provider,
            configured=False,
            reachable=False,
            model_name=payload.model_name,
            detail=str(exc),
        )
    result = adapter.test_connection(payload.model_name)
    return TestConnectionResponse(**result)


@router.post("/llm/generate", response_model=LLMGenerateResponse)
def generate_llm_response(
    payload: LLMGenerateRequest,
    current_user: User = Depends(require_roles("admin", "researcher")),
):
    try:
        adapter = llm_registry.get_adapter(
            payload.provider,
            allow_sandbox_fallback=payload.use_sandbox_fallback,
        )
        result = adapter.generate(
            LLMRequest(
                prompt=payload.prompt,
                model_name=payload.model_name or getattr(adapter, "default_model", "default"),
                system_prompt=payload.system_prompt,
                temperature=payload.temperature,
                max_tokens=payload.max_tokens,
            )
        )
    except ProviderConfigError as exc:
        raise HTTPException(
            status_code=status.HTTP_424_FAILED_DEPENDENCY,
            detail=str(exc),
        )
    except ProviderExecutionError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        )

    return LLMGenerateResponse(
        provider=result.provider,
        model_name=result.model_name,
        text=result.text,
        latency_ms=result.latency_ms,
        input_tokens=result.input_tokens,
        output_tokens=result.output_tokens,
        estimated_cost_usd=result.estimated_cost_usd,
        is_sandbox=result.is_sandbox,
        raw_metadata=result.raw_metadata,
    )


@router.post("/llm/compare", response_model=LLMCompareResponse)
def compare_llm_models(
    payload: LLMCompareRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "researcher")),
):
    models = db.scalars(
        select(LLMModel).where(LLMModel.id.in_(payload.model_ids))
    ).all()
    if not models:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No matching models found for provided model_ids.",
        )

    def _run_model(m: LLMModel) -> LLMCompareItem:
        try:
            adapter = llm_registry.get_adapter(
                m.provider, allow_sandbox_fallback=payload.use_sandbox_fallback
            )
            res = adapter.generate(
                LLMRequest(
                    prompt=payload.prompt,
                    model_name=m.model_name,
                    system_prompt=payload.system_prompt,
                    temperature=payload.temperature,
                    max_tokens=payload.max_tokens,
                )
            )
            return LLMCompareItem(
                model_id=m.id,
                provider=m.provider,
                model_name=m.model_name,
                display_name=m.display_name,
                status="completed",
                result=LLMGenerateResponse(
                    provider=res.provider,
                    model_name=res.model_name,
                    text=res.text,
                    latency_ms=res.latency_ms,
                    input_tokens=res.input_tokens,
                    output_tokens=res.output_tokens,
                    estimated_cost_usd=res.estimated_cost_usd,
                    is_sandbox=res.is_sandbox,
                    raw_metadata=res.raw_metadata,
                ),
            )
        except Exception as exc:
            return LLMCompareItem(
                model_id=m.id,
                provider=m.provider,
                model_name=m.model_name,
                display_name=m.display_name,
                status="error",
                error=str(exc),
            )

    with ThreadPoolExecutor(max_workers=min(len(models), 4)) as pool:
        items = list(pool.map(_run_model, models))

    return LLMCompareResponse(prompt=payload.prompt, results=items)
