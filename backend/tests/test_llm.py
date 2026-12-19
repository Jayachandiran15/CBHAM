from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.rate_limit import auth_rate_limiter
from app.db.init_db import seed_reference_data
from app.db.session import get_db
from app.llm.base import LLMRequest, ProviderConfigError
from app.llm.gemini_adapter import GeminiAdapter
from app.llm.llama_adapter import LlamaAdapter
from app.llm.openai_adapter import OpenAIAdapter
from app.llm.registry import llm_registry
from app.main import app
from app.models import Base


@pytest.fixture()
def llm_client():
    auth_rate_limiter.reset()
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
                "email": "llm-tester@cbham.ai",
                "full_name": "LLM Tester",
                "password": "StrongPassword!2026",
            },
        ).json()
        headers = {"Authorization": f"Bearer {reg['access_token']}"}
        yield client, headers
    app.dependency_overrides.clear()


def test_unconfigured_adapters_fail_explicitly():
    openai_adapter = OpenAIAdapter(api_key="")
    gemini_adapter = GeminiAdapter(api_key="")
    llama_adapter = LlamaAdapter(api_key="", base_url="https://api.groq.com/openai/v1")

    assert not openai_adapter.is_configured()
    assert not gemini_adapter.is_configured()
    assert not llama_adapter.is_configured()

    with pytest.raises(ProviderConfigError):
        openai_adapter.generate(LLMRequest(prompt="test", model_name="gpt-4o-mini"))


def test_openai_and_llama_and_gemini_adapters_with_mocked_clients():
    fake_openai_resp = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="Mars orbits in 687 days."), finish_reason="stop")],
        usage=SimpleNamespace(prompt_tokens=10, completion_tokens=8),
    )
    with patch("app.llm.openai_adapter.OpenAI") as mock_openai:
        mock_openai.return_value.chat.completions.create.return_value = fake_openai_resp
        res = OpenAIAdapter(api_key="sk-test").generate(
            LLMRequest(prompt="Mars orbit?", model_name="gpt-4o-mini")
        )
        assert res.provider == "openai"
        assert res.text == "Mars orbits in 687 days."
        assert res.input_tokens == 10
        assert res.output_tokens == 8
        assert res.estimated_cost_usd is not None
        assert res.is_sandbox is False

    with patch("app.llm.llama_adapter.OpenAI") as mock_llama:
        mock_llama.return_value.chat.completions.create.return_value = fake_openai_resp
        res = LlamaAdapter(api_key="gsk-test", base_url="https://api.groq.com/openai/v1").generate(
            LLMRequest(prompt="Mars orbit?", model_name="llama-3.3-70b-versatile")
        )
        assert res.provider == "llama"
        assert res.is_sandbox is False

    fake_gemini_resp = SimpleNamespace(
        text="Mars orbital period is 687 days.",
        usage_metadata=SimpleNamespace(prompt_token_count=9, candidates_token_count=7),
    )
    with patch("app.llm.gemini_adapter.genai.Client") as mock_genai:
        mock_genai.return_value.models.generate_content.return_value = fake_gemini_resp
        res = GeminiAdapter(api_key="gem-test").generate(
            LLMRequest(prompt="Mars orbit?", model_name="gemini-2.5-flash")
        )
        assert res.provider == "gemini"
        assert res.output_tokens == 7
        assert res.is_sandbox is False


def test_models_and_compare_endpoints(llm_client):
    client, headers = llm_client

    models_res = client.get("/api/v1/models", headers=headers)
    assert models_res.status_code == 200
    models = models_res.json()
    assert len(models) == 3
    assert {m["provider"] for m in models} == {"openai", "gemini", "llama"}

    # Explicit sandbox generate works cleanly and flags is_sandbox=True
    gen_res = client.post(
        "/api/v1/llm/generate",
        headers=headers,
        json={
            "provider": "openai",
            "model_name": "gpt-4o-mini",
            "prompt": "What is the orbital period of Mars?",
            "use_sandbox_fallback": True,
        },
    )
    assert gen_res.status_code == 200
    assert "687" in gen_res.json()["text"]
    assert gen_res.json()["is_sandbox"] is True

    # Without sandbox fallback and without live key, returns explicit 424
    if not llm_registry.status_map().get("openai"):
        missing_res = client.post(
            "/api/v1/llm/generate",
            headers=headers,
            json={
                "provider": "openai",
                "prompt": "Hello",
                "use_sandbox_fallback": False,
            },
        )
        assert missing_res.status_code == 424

    # Multi-model comparison across all 3 seeded models
    cmp_res = client.post(
        "/api/v1/llm/compare",
        headers=headers,
        json={
            "prompt": "What is the orbital period of Mars?",
            "model_ids": [m["id"] for m in models],
            "use_sandbox_fallback": True,
        },
    )
    assert cmp_res.status_code == 200
    cmp_data = cmp_res.json()
    assert len(cmp_data["results"]) == 3
    assert all(item["status"] == "completed" for item in cmp_data["results"])
