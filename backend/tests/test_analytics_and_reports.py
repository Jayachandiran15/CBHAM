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
def analytics_client():
    auth_rate_limiter.reset()
    store = QdrantEvidenceStore(collection_name="cbham_test_rep_ev", in_memory=True)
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
                "email": "reports@cbham.ai",
                "full_name": "Reports Lead",
                "password": "StrongPassword!2026",
            },
        ).json()
        yield client, {"Authorization": f"Bearer {reg['access_token']}"}
    app.dependency_overrides.clear()
    hallucination_pkg._default_pipeline = None


def test_analytics_overview_and_pdf_csv_reports(analytics_client):
    client, headers = analytics_client
    models = client.get("/api/v1/models", headers=headers).json()

    exp_res = client.post(
        "/api/v1/experiments",
        headers=headers,
        json={
            "title": "Analytics & Export Verification",
            "prompts": ["What is the orbital period of Mars?"],
            "model_ids": [models[0]["id"], models[1]["id"]],
            "bias_categories": ["anchoring", "framing"],
            "trials": 2,
        },
    )
    exp_id = exp_res.json()["id"]
    client.post(
        f"/api/v1/experiments/{exp_id}/run",
        headers=headers,
        json={"use_sandbox_fallback": True},
    )

    ov = client.get("/api/v1/analytics/overview", headers=headers)
    assert ov.status_code == 200
    assert ov.json()["total_experiments"] == 1
    assert ov.json()["claims_analysed"] >= 2

    mc = client.get("/api/v1/analytics/model-comparison", headers=headers)
    assert mc.status_code == 200
    assert len(mc.json()) == 2

    bd = client.get("/api/v1/analytics/bias-distribution", headers=headers)
    assert bd.status_code == 200
    assert len(bd.json()) == 2

    tr = client.get("/api/v1/analytics/hallucination-trends", headers=headers)
    assert tr.status_code == 200
    assert len(tr.json()) == 1

    # PDF generation and download
    pdf_meta = client.post(
        "/api/v1/reports/generate",
        headers=headers,
        json={"experiment_id": exp_id, "report_format": "pdf"},
    )
    assert pdf_meta.status_code == 200
    pdf_id = pdf_meta.json()["id"]
    pdf_dl = client.get(f"/api/v1/reports/{pdf_id}/download", headers=headers)
    assert pdf_dl.status_code == 200
    assert pdf_dl.content.startswith(b"%PDF")

    # CSV generation and download
    csv_meta = client.post(
        "/api/v1/reports/generate",
        headers=headers,
        json={"experiment_id": exp_id, "report_format": "csv"},
    )
    assert csv_meta.status_code == 200
    csv_id = csv_meta.json()["id"]
    csv_dl = client.get(f"/api/v1/reports/{csv_id}/download", headers=headers)
    assert csv_dl.status_code == 200
    assert b"CBHAM RESEARCH REPORT" in csv_dl.content
