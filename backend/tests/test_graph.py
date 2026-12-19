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
def graph_client():
    auth_rate_limiter.reset()
    store = QdrantEvidenceStore(collection_name="cbham_test_graph_ev", in_memory=True)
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
                "email": "graph@cbham.ai",
                "full_name": "Graph Architect",
                "password": "StrongPassword!2026",
            },
        ).json()
        yield client, {"Authorization": f"Bearer {reg['access_token']}"}
    app.dependency_overrides.clear()
    hallucination_pkg._default_pipeline = None


def test_knowledge_graph_experiment_claim_and_query_endpoints(graph_client):
    client, headers = graph_client
    models = client.get("/api/v1/models", headers=headers).json()

    exp_res = client.post(
        "/api/v1/experiments",
        headers=headers,
        json={
            "title": "Graph Provenance Audit",
            "prompts": ["What is the orbital period of Mars?"],
            "model_ids": [models[0]["id"]],
            "bias_categories": ["anchoring"],
            "trials": 1,
        },
    )
    exp_id = exp_res.json()["id"]
    client.post(
        f"/api/v1/experiments/{exp_id}/run",
        headers=headers,
        json={"use_sandbox_fallback": True},
    )

    graph_res = client.get(f"/api/v1/graph/experiment/{exp_id}", headers=headers)
    assert graph_res.status_code == 200
    g = graph_res.json()
    node_types = {n["node_type"] for n in g["nodes"]}
    assert {"Experiment", "Prompt", "Model", "Response", "Claim", "HallucinationVerdict"}.issubset(
        node_types
    )
    assert len(g["edges"]) >= 5

    # Claim subgraph endpoint
    claim_node = next(n for n in g["nodes"] if n["node_type"] == "Claim")
    claim_uuid = claim_node["id"].split(":", 1)[1]
    sub_res = client.get(f"/api/v1/graph/claim/{claim_uuid}", headers=headers)
    assert sub_res.status_code == 200
    assert any(n["node_type"] == "HallucinationVerdict" for n in sub_res.json()["nodes"])

    # Filtered query endpoint
    q_res = client.post(
        "/api/v1/graph/query",
        headers=headers,
        json={
            "experiment_id": exp_id,
            "node_types": ["Claim", "HallucinationVerdict"],
            "search": "Mars",
        },
    )
    assert q_res.status_code == 200
    assert all(n["node_type"] in {"Claim", "HallucinationVerdict"} for n in q_res.json()["nodes"])
