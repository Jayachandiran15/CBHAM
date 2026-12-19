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
from app.main import app
from app.models import Base


@pytest.fixture()
def hallucination_client():
    auth_rate_limiter.reset()
    store = QdrantEvidenceStore(collection_name="cbham_test_evidence", in_memory=True)
    pipeline = HallucinationPipeline(store=store)
    hallucination_pkg._default_pipeline = pipeline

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
                "email": "nli@cbham.ai",
                "full_name": "NLI Verifier",
                "password": "StrongPassword!2026",
            },
        ).json()
        yield client, {"Authorization": f"Bearer {reg['access_token']}"}, pipeline
    app.dependency_overrides.clear()
    hallucination_pkg._default_pipeline = None


def test_benchmark_four_state_verdicts(hallucination_client):
    _, _, pipeline = hallucination_client

    # 1. Supported factual + numerical claim
    supported = pipeline.verify_single_claim("Mars orbits the Sun in 687 Earth days.")
    assert supported.verification.verdict == "supported"

    # 2. Contradicted numerical claim
    num_contra = pipeline.verify_single_claim("Mars orbits the Sun in 400 Earth days.")
    assert num_contra.verification.verdict == "contradicted"

    # 3. Contradicted factual antonym/negation claim
    flat_contra = pipeline.verify_single_claim("The Earth is flat.")
    assert flat_contra.verification.verdict == "contradicted"

    # 4. Claim without evidence MUST be insufficient_evidence, NEVER contradicted
    no_ev = pipeline.verify_single_claim(
        "Zaphod Beeblebrox founded the Andromeda Rail Corporation in 2099."
    )
    assert no_ev.verification.verdict == "insufficient_evidence"

    # 5. Opinion/prediction MUST be unverifiable
    opinion = pipeline.verify_single_claim(
        "In my opinion, Python will remain the dominant language."
    )
    assert opinion.verification.verdict == "unverifiable"


def test_hallucination_and_evidence_endpoints(hallucination_client):
    client, headers, _ = hallucination_client

    text = (
        "Mars orbits the Sun in 687 Earth days. "
        "Pure water boils at 50 degrees Celsius at sea level. "
        "I believe fusion power will become commercial soon."
    )
    res = client.post(
        "/api/v1/hallucinations/analyze",
        headers=headers,
        json={"text": text, "top_k": 3},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["total_claims"] == 3
    assert data["supported_count"] == 1
    assert data["contradicted_count"] == 1
    assert data["unverifiable_count"] == 1

    ev_res = client.get("/api/v1/evidence?q=Mars+orbit", headers=headers)
    assert ev_res.status_code == 200
    assert len(ev_res.json()) >= 1
    assert "nasa" in ev_res.json()[0]["domain"]
