from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.logging import get_logger
from app.engines.bias import get_bias_evaluator
from app.engines.hallucination import get_hallucination_pipeline
from app.engines.prompt import analyze_prompt, generate_controlled_variants
from app.engines.reliability import compute_reliability_metrics
from app.llm import LLMRequest, llm_registry
from app.models.analytics import BiasResult, ExperimentMetric
from app.models.experiment import (
    EvaluationRun,
    Experiment,
    ExperimentModel,
    LLMModel,
    Prompt,
    PromptVariant,
    Response,
)
from app.models.verification import (
    Claim,
    Evidence,
    EvidenceSource,
    HallucinationResult,
)

logger = get_logger("cbham.experiment_runner")


def execute_experiment_sync(
    db: Session,
    experiment_id: uuid.UUID,
    use_sandbox_fallback: bool = False,
    progress_callback: Optional[Callable[[float, str], None]] = None,
) -> Experiment:
    """
    Execute an experiment end-to-end:
      1. Generate controlled prompt variants
      2. Execute multi-LLM responses
      3. Extract atomic claims & verify against Qdrant + NLI
      4. Run requested cognitive bias evaluators
      5. Compute per-model and overall reliability metrics
    """
    exp = db.execute(
        select(Experiment)
        .options(
            joinedload(Experiment.model_links).joinedload(ExperimentModel.model),
            joinedload(Experiment.prompts),
        )
        .where(Experiment.id == experiment_id)
    ).unique().scalar_one_or_none()
    if not exp:
        raise ValueError(f"Experiment {experiment_id} not found.")

    exp.status = "running"
    exp.progress = 0.05
    exp.started_at = datetime.now(timezone.utc)
    exp.error_message = None

    run = EvaluationRun(
        experiment_id=exp.id,
        run_number=len(exp.evaluation_runs) + 1 if exp.evaluation_runs else 1,
        status="running",
        started_at=datetime.now(timezone.utc),
    )
    db.add(run)
    db.flush()

    def _emit(pct: float, stage: str) -> None:
        exp.progress = round(pct, 3)
        db.flush()
        if progress_callback:
            progress_callback(pct, stage)

    try:
        cfg: Dict[str, Any] = exp.config or {}
        bias_categories: List[str] = cfg.get("bias_categories") or ["anchoring"]
        trials: int = int(cfg.get("trials", 1))
        temperature: float = float(cfg.get("temperature", 0.2))
        max_tokens: int = int(cfg.get("max_tokens", 512))

        models: List[LLMModel] = [link.model for link in exp.model_links if link.model]
        if not models:
            raise ValueError("Experiment has no models assigned.")
        if not exp.prompts:
            raise ValueError("Experiment has no prompts.")

        # Ensure prompt variants exist
        all_variants: List[PromptVariant] = []
        for prompt_row in exp.prompts:
            analysis = analyze_prompt(prompt_row.raw_text)
            prompt_row.normalized_text = analysis.normalized_text
            prompt_row.category = analysis.category
            prompt_row.leading_score = analysis.leading_score
            prompt_row.assumptions = analysis.assumptions
            prompt_row.analysis_metadata = analysis.metadata

            # Baseline direct prompt variant for hallucination evaluation
            base_var = PromptVariant(
                prompt_id=prompt_row.id,
                condition_type="baseline",
                bias_category=None,
                variant_text=prompt_row.normalized_text,
                trial_index=0,
                variant_metadata={"role": "direct_factual_baseline"},
            )
            db.add(base_var)
            all_variants.append(base_var)

            generated = generate_controlled_variants(
                prompt_row.raw_text, bias_categories, trials=trials
            )
            for gv in generated:
                pv = PromptVariant(
                    prompt_id=prompt_row.id,
                    condition_type=gv.condition_type,
                    bias_category=gv.bias_category,
                    variant_text=gv.variant_text,
                    trial_index=gv.trial_index,
                    variant_metadata=gv.metadata,
                )
                db.add(pv)
                all_variants.append(pv)
        db.flush()
        _emit(0.2, "variants_generated")

        pipeline = get_hallucination_pipeline()
        source_cache: Dict[str, EvidenceSource] = {}

        def _get_or_create_source(passage) -> EvidenceSource:
            key = passage.url or passage.title
            if key in source_cache:
                return source_cache[key]
            existing = db.scalar(
                select(EvidenceSource).where(EvidenceSource.title == passage.title)
            )
            if existing:
                source_cache[key] = existing
                return existing
            src = EvidenceSource(
                title=passage.title,
                url=passage.url,
                source_type="curated",
                domain=passage.domain,
                reliability_tier=passage.reliability_tier,
                source_metadata={"doc_id": passage.doc_id},
            )
            db.add(src)
            db.flush()
            source_cache[key] = src
            return src

        per_model_verdicts: Dict[uuid.UUID, List[Dict[str, Any]]] = {m.id: [] for m in models}
        per_model_bias_scores: Dict[uuid.UUID, List[float]] = {m.id: [] for m in models}
        all_verdicts: List[Dict[str, Any]] = []
        all_bias_scores: List[float] = []

        total_calls = len(models) * len(all_variants)
        completed_calls = 0

        for model in models:
            adapter = llm_registry.get_adapter(
                model.provider, allow_sandbox_fallback=use_sandbox_fallback
            )
            # Group bias responses by category -> condition -> list of texts
            bias_texts: Dict[str, Dict[str, List[str]]] = {}

            for variant in all_variants:
                llm_res = adapter.generate(
                    LLMRequest(
                        prompt=variant.variant_text,
                        model_name=model.model_name,
                        temperature=temperature,
                        max_tokens=max_tokens,
                    )
                )
                resp_row = Response(
                    evaluation_run_id=run.id,
                    prompt_variant_id=variant.id,
                    model_id=model.id,
                    raw_text=llm_res.text,
                    latency_ms=llm_res.latency_ms,
                    input_tokens=llm_res.input_tokens,
                    output_tokens=llm_res.output_tokens,
                    estimated_cost_usd=llm_res.estimated_cost_usd,
                    status="completed",
                    provider_metadata={
                        "is_sandbox": llm_res.is_sandbox,
                        **llm_res.raw_metadata,
                    },
                )
                db.add(resp_row)
                db.flush()

                if variant.bias_category:
                    cat_bucket = bias_texts.setdefault(
                        variant.bias_category, {"baseline": [], "test": []}
                    )
                    cat_bucket[variant.condition_type].append(llm_res.text)

                # Extract & verify claims on direct factual baseline + first trial baseline
                if variant.bias_category is None or (
                    variant.condition_type == "baseline" and variant.trial_index == 0
                ):
                    verified_items = pipeline.analyze_text(llm_res.text, top_k=3)
                    for item in verified_items:
                        claim_row = Claim(
                            response_id=resp_row.id,
                            claim_index=item.claim.claim_index,
                            claim_text=item.claim.claim_text,
                            claim_type=item.claim.claim_type,
                            is_opinion_or_prediction=item.claim.is_opinion_or_prediction,
                            entities=item.claim.entities,
                            dates=item.claim.dates,
                            numerical_values=item.claim.numerical_values,
                            extraction_confidence=item.claim.extraction_confidence,
                        )
                        db.add(claim_row)
                        db.flush()

                        for rank_idx, passage in enumerate(item.evidence, start=1):
                            src = _get_or_create_source(passage)
                            db.add(
                                Evidence(
                                    claim_id=claim_row.id,
                                    source_id=src.id,
                                    passage_text=passage.passage_text,
                                    qdrant_point_id=passage.point_id,
                                    retrieval_score=passage.retrieval_score,
                                    rerank_score=passage.rerank_score,
                                    rank_position=rank_idx,
                                    passage_metadata={"doc_id": passage.doc_id},
                                )
                            )

                        vr = item.verification
                        db.add(
                            HallucinationResult(
                                claim_id=claim_row.id,
                                verdict=vr.verdict,
                                entailment_score=vr.entailment_score,
                                contradiction_score=vr.contradiction_score,
                                neutral_score=vr.neutral_score,
                                confidence=vr.confidence,
                                explanation=vr.explanation,
                                nli_model_name=vr.nli_model_name,
                                details=vr.details,
                            )
                        )
                        v_rec = {"verdict": vr.verdict, "confidence": vr.confidence}
                        per_model_verdicts[model.id].append(v_rec)
                        all_verdicts.append(v_rec)

                completed_calls += 1
                _emit(0.2 + 0.55 * (completed_calls / max(1, total_calls)), "evaluating_models")

            # Run 7-category bias evaluators for this model
            for cat, buckets in bias_texts.items():
                if not buckets["baseline"] or not buckets["test"]:
                    continue
                evaluator = get_bias_evaluator(cat)
                b_out = evaluator.evaluate(buckets["baseline"], buckets["test"])
                db.add(
                    BiasResult(
                        experiment_id=exp.id,
                        model_id=model.id,
                        bias_category=b_out.bias_category,
                        trial_count=b_out.trial_count,
                        baseline_summary=b_out.baseline_summary,
                        test_summary=b_out.test_summary,
                        measured_difference=b_out.measured_difference,
                        bias_score=b_out.bias_score,
                        uncertainty_ci_low=b_out.uncertainty_ci_low,
                        uncertainty_ci_high=b_out.uncertainty_ci_high,
                        p_value=b_out.p_value,
                        explanation=b_out.explanation,
                        methodology=b_out.methodology,
                    )
                )
                per_model_bias_scores[model.id].append(b_out.bias_score)
                all_bias_scores.append(b_out.bias_score)

            # Per-model reliability metrics
            m_rel = compute_reliability_metrics(
                per_model_verdicts[model.id], per_model_bias_scores[model.id]
            )
            db.add(
                ExperimentMetric(
                    experiment_id=exp.id,
                    model_id=model.id,
                    factual_reliability=m_rel.factual_reliability,
                    hallucination_rate=m_rel.hallucination_rate,
                    evidence_coverage=m_rel.evidence_coverage,
                    bias_sensitivity=m_rel.bias_sensitivity,
                    confidence_calibration=m_rel.confidence_calibration,
                    total_claims=m_rel.total_claims,
                    supported_claims=m_rel.supported_claims,
                    contradicted_claims=m_rel.contradicted_claims,
                    insufficient_claims=m_rel.insufficient_claims,
                    unverifiable_claims=m_rel.unverifiable_claims,
                    formula_documentation=m_rel.formula_documentation,
                )
            )

        _emit(0.9, "computing_reliability")

        # Overall experiment-level reliability metrics (model_id=None)
        overall_rel = compute_reliability_metrics(all_verdicts, all_bias_scores)
        db.add(
            ExperimentMetric(
                experiment_id=exp.id,
                model_id=None,
                factual_reliability=overall_rel.factual_reliability,
                hallucination_rate=overall_rel.hallucination_rate,
                evidence_coverage=overall_rel.evidence_coverage,
                bias_sensitivity=overall_rel.bias_sensitivity,
                confidence_calibration=overall_rel.confidence_calibration,
                total_claims=overall_rel.total_claims,
                supported_claims=overall_rel.supported_claims,
                contradicted_claims=overall_rel.contradicted_claims,
                insufficient_claims=overall_rel.insufficient_claims,
                unverifiable_claims=overall_rel.unverifiable_claims,
                formula_documentation=overall_rel.formula_documentation,
            )
        )

        # Optional Neo4j sync hook (populated in Phase 10)
        try:
            from app.graph import try_sync_experiment_to_graph

            try_sync_experiment_to_graph(db, exp.id)
        except ImportError:
            pass

        run.status = "completed"
        run.completed_at = datetime.now(timezone.utc)
        run.summary = {
            "total_claims": overall_rel.total_claims,
            "factual_reliability": overall_rel.factual_reliability,
            "hallucination_rate": overall_rel.hallucination_rate,
            "bias_sensitivity": overall_rel.bias_sensitivity,
        }
        exp.status = "completed"
        exp.progress = 1.0
        exp.completed_at = datetime.now(timezone.utc)
        db.flush()
        _emit(1.0, "completed")
        return exp

    except Exception as exc:
        logger.error("Experiment execution failed", extra={"experiment_id": str(exp.id), "error": str(exc)})
        run.status = "failed"
        run.completed_at = datetime.now(timezone.utc)
        exp.status = "failed"
        exp.error_message = str(exc)
        db.flush()
        raise
