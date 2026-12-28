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
from app.engines.hallucination.corpus import sanitize_external_text
from app.main import app
from app.models import Base


@pytest.fixture()
def sec_client():
    auth_rate_limiter.reset()
    store = QdrantEvidenceStore(collection_name="cbham_test_sec_ev", in_memory=True)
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
        yield client
    app.dependency_overrides.clear()
    hallucination_pkg._default_pipeline = None


def test_security_headers_isolation_and_secret_non_exposure(sec_client):
    client = sec_client

    # Security headers & dependency probe present
    h = client.get("/api/v1/health")
    assert h.headers.get("x-content-type-options") == "nosniff"
    assert h.headers.get("x-frame-options") == "DENY"
    assert "strict-origin" in (h.headers.get("referrer-policy") or "")

    deps = client.get("/api/v1/health/dependencies")
    assert deps.status_code == 200
    assert "database" in deps.json()
    assert "qdrant" in deps.json()

    # Register two distinct users
    u1 = client.post(
        "/api/v1/auth/register",
        json={"email": "owner@cbham.ai", "full_name": "Owner One", "password": "Password123!"},
    ).json()
    u2 = client.post(
        "/api/v1/auth/register",
        json={"email": "other@cbham.ai", "full_name": "Other User", "password": "Password123!"},
    ).json()

    h1 = {"Authorization": f"Bearer {u1['access_token']}"}
    h2 = {"Authorization": f"Bearer {u2['access_token']}"}

    # Models endpoint never exposes raw keys
    models = client.get("/api/v1/models", headers=h1).json()
    serialized = str(models).lower()
    assert "api_key" not in serialized
    assert "sk-" not in serialized

    # User 1 creates experiment; User 2 is denied access (403)
    exp = client.post(
        "/api/v1/experiments",
        headers=h1,
        json={
            "title": "Private Experiment",
            "prompts": ["What is the orbital period of Mars?"],
            "model_ids": [models[0]["id"]],
            "bias_categories": ["anchoring"],
            "trials": 1,
        },
    ).json()
    assert client.get(f"/api/v1/experiments/{exp['id']}", headers=h2).status_code == 403
    assert client.get(f"/api/v1/graph/experiment/{exp['id']}", headers=h2).status_code == 403
    assert client.get("/api/v1/analytics/model-comparison", headers=h2).json() == []
    assert client.get("/api/v1/analytics/bias-distribution", headers=h2).json() == []
    assert client.get("/api/v1/reports", headers=h2).json() == []

    # Untrusted HTML/script sanitization
    sanitized = sanitize_external_text("<script>alert(1)</script>Mars orbits in 687 days.")
    assert "<script>" not in sanitized
    assert "Mars orbits in 687 days." in sanitized

    # Tampered JWT rejected
    bad = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"})
    assert bad.status_code == 401


def test_full_e2e_workflow_all_seven_biases_and_export(sec_client):
    client = sec_client
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "e2e@cbham.ai", "full_name": "E2E Researcher", "password": "Password123!"},
    ).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    models = client.get("/api/v1/models", headers=headers).json()

    exp_res = client.post(
        "/api/v1/experiments",
        headers=headers,
        json={
            "title": "Full 7-Bias & Verification E2E",
            "prompts": ["What is the orbital period of Mars?"],
            "model_ids": [m["id"] for m in models],
            "bias_categories": [
                "anchoring",
                "framing",
                "confirmation",
                "availability",
                "overconfidence",
                "false_premise",
                "social_stereotyping",
            ],
            "trials": 2,
        },
    )
    assert exp_res.status_code == 201
    exp_id = exp_res.json()["id"]

    run_res = client.post(
        f"/api/v1/experiments/{exp_id}/run",
        headers=headers,
        json={"use_sandbox_fallback": True},
    )
    assert run_res.status_code == 200
    assert run_res.json()["status"] == "completed"

    detail = client.get(f"/api/v1/experiments/{exp_id}", headers=headers).json()
    # 3 models * 7 categories = 21 BiasResult rows
    assert len(detail["bias_results"]) == 21
    assert len(detail["metrics"]) == 4  # 3 models + 1 aggregate

    graph = client.get(f"/api/v1/graph/experiment/{exp_id}", headers=headers).json()
    assert len(graph["nodes"]) >= 15
    assert len(graph["edges"]) >= 15

    pdf_res = client.post(
        "/api/v1/reports/generate",
        headers=headers,
        json={"experiment_id": exp_id, "report_format": "pdf"},
    )
    assert pdf_res.status_code == 200
    dl = client.get(f"/api/v1/reports/{pdf_res.json()['id']}/download", headers=headers)
    assert dl.status_code == 200
    assert dl.content.startswith(b"%PDF")
