from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.init_db import seed_reference_data
from app.models import (
    Base,
    Claim,
    Experiment,
    ExperimentModel,
    HallucinationResult,
    LLMModel,
    Prompt,
    PromptVariant,
    Response,
    Role,
    User,
)

EXPECTED_TABLES = {
    "roles",
    "users",
    "audit_logs",
    "models",
    "experiments",
    "experiment_models",
    "evaluation_runs",
    "prompts",
    "prompt_variants",
    "responses",
    "claims",
    "evidence_sources",
    "evidence",
    "hallucination_results",
    "human_annotations",
    "bias_results",
    "experiment_metrics",
    "reports",
}


def test_metadata_contains_all_18_tables():
    assert set(Base.metadata.tables.keys()) == EXPECTED_TABLES


def test_schema_relationships_and_seed_data():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)

    with Session(engine) as db:
        seed_reference_data(db)
        roles = db.query(Role).all()
        models = db.query(LLMModel).all()
        assert {r.name for r in roles} == {"admin", "researcher", "viewer"}
        assert {m.provider for m in models} == {"openai", "gemini", "llama"}

        researcher_role = next(r for r in roles if r.name == "researcher")
        user = User(
            email="researcher@cbham.ai",
            full_name="Test Researcher",
            hashed_password="hashed-value",
            role_id=researcher_role.id,
        )
        db.add(user)
        db.flush()

        exp = Experiment(
            owner_id=user.id,
            title="Baseline Reliability Check",
            experiment_type="combined",
            status="pending",
            config={"trials": 3},
        )
        db.add(exp)
        db.flush()

        db.add(ExperimentModel(experiment_id=exp.id, model_id=models[0].id))
        prompt = Prompt(
            experiment_id=exp.id,
            raw_text="What is the orbital period of Mars?",
            normalized_text="what is the orbital period of mars?",
        )
        db.add(prompt)
        db.flush()

        variant = PromptVariant(
            prompt_id=prompt.id,
            condition_type="baseline",
            variant_text=prompt.raw_text,
        )
        db.add(variant)
        db.flush()

        response = Response(
            prompt_variant_id=variant.id,
            model_id=models[0].id,
            raw_text="Mars orbits the Sun in 687 Earth days.",
            latency_ms=120.5,
            input_tokens=12,
            output_tokens=10,
        )
        db.add(response)
        db.flush()

        claim = Claim(
            response_id=response.id,
            claim_index=0,
            claim_text="Mars orbits the Sun in 687 Earth days.",
            claim_type="factual",
        )
        db.add(claim)
        db.flush()

        verdict = HallucinationResult(
            claim_id=claim.id,
            verdict="supported",
            entailment_score=0.92,
            contradiction_score=0.02,
            neutral_score=0.06,
            confidence=0.92,
            explanation="Verified against planetary telemetry.",
        )
        db.add(verdict)
        db.commit()

        assert exp.owner.email == "researcher@cbham.ai"
        assert claim.hallucination_result.verdict == "supported"
