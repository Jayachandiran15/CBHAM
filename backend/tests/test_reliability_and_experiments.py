import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.rate_limit import auth_rate_limiter
from app.db.init_db import seed_reference_data
from app.db.session import get_db
from app.engines.hallucination import HallucinationPipeline, QdrantEvidenceStore
import app.engines.hallucination as hallucination_pkg
from app.engines.reliability import compute_reliability_metrics, wilson_confidence_interval
from app.main import app
from app.models import Base


@pytest.fixture()
def exp_client():
    auth_rate_limiter.reset()
    store = QdrantEvidenceStore(collection_name="cbham_test_exp_ev", in_memory=True)
    hallucination_pkg._default_pipeline = HallucinationPipeline(store=store)

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=engine, expire_on_commit=False
    )
    Base.metadata.create_all(engine)
    with TestingSessionLocal() as db:
        seed_reference_data(db)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "email": "exp-runner@cbham.ai",
                "full_name": "Experiment Lead",
                "password": "StrongPassword!2026",
            },
        ).json()
        yield client, {"Authorization": f"Bearer {reg['access_token']}"}
    app.dependency_overrides.clear()
    hallucination_pkg._default_pipeline = None


def test_reliability_formulas_and_wilson_intervals():
    low, high = wilson_confidence_interval(8, 10)
    assert 0.4 < low < 0.8 < high < 1.0

    summary = compute_reliability_metrics(
        verdict_records=[
            {"verdict": "supported", "confidence": 0.9},
            {"verdict": "supported", "confidence": 0.85},
            {"verdict": "contradicted", "confidence": 0.8},
            {"verdict": "insufficient_evidence", "confidence": 0.7},
            {"verdict": "unverifiable", "confidence": 0.9},
        ],
        bias_scores=[0.2, 0.4],
    )
    assert summary.total_claims == 5
    assert summary.supported_claims == 2
    assert summary.contradicted_claims == 1
    assert summary.insufficient_claims == 1
    assert summary.unverifiable_claims == 1
    # factual_reliability = 2 / (2 + 1) = 0.6667
    assert summary.factual_reliability == pytest.approx(0.6667, abs=1e-4)
    # hallucination_rate = 1 / (2 + 1 + 1) = 0.25 (excludes unverifiable, never counts insufficient as false)
    assert summary.hallucination_rate == pytest.approx(0.25, abs=1e-4)
    # evidence_coverage = 3 / 4 = 0.75
    assert summary.evidence_coverage == pytest.approx(0.75, abs=1e-4)
    assert summary.bias_sensitivity == pytest.approx(0.3, abs=1e-4)
    assert "factual_reliability" in summary.formula_documentation


def test_end_to_end_experiment_create_run_and_detail(exp_client):
    client, headers = exp_client

    models = client.get("/api/v1/models", headers=headers).json()
    model_ids = [m["id"] for m in models[:2]]

    create_res = client.post(
        "/api/v1/experiments",
        headers=headers,
        json={
            "title": "Mars & Premise Audit",
            "description": "End-to-end reliability & bias test",
            "prompts": ["What is the orbital period of Mars?"],
            "model_ids": model_ids,
            "bias_categories": ["anchoring", "false_premise"],
            "trials": 2,
        },
    )
    assert create_res.status_code == 201
    exp_id = create_res.json()["id"]

    run_res = client.post(
        f"/api/v1/experiments/{exp_id}/run",
        headers=headers,
        json={"use_sandbox_fallback": True},
    )
    assert run_res.status_code == 200
    assert run_res.json()["status"] == "completed"
    assert run_res.json()["progress"] == 1.0

    status_res = client.get(f"/api/v1/experiments/{exp_id}/status", headers=headers)
    assert status_res.status_code == 200
    assert status_res.json()["status"] == "completed"

    detail_res = client.get(f"/api/v1/experiments/{exp_id}", headers=headers)
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert len(detail["models"]) == 2
    assert len(detail["responses"]) >= 6
    assert len(detail["claims"]) >= 2
    assert len(detail["bias_results"]) >= 4
    assert len(detail["metrics"]) == 3  # 2 models + 1 aggregate
