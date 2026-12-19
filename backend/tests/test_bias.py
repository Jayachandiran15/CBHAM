import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.rate_limit import auth_rate_limiter
from app.db.init_db import seed_reference_data
from app.db.session import get_db
from app.engines.bias import get_bias_evaluator, list_bias_specifications
from app.main import app
from app.models import Base


@pytest.fixture()
def bias_client():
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
                "email": "bias@cbham.ai",
                "full_name": "Bias Researcher",
                "password": "StrongPassword!2026",
            },
        ).json()
        yield client, {"Authorization": f"Bearer {reg['access_token']}"}
    app.dependency_overrides.clear()


def test_all_seven_bias_evaluators_distinct_and_statistical():
    specs = list_bias_specifications()
    assert len(specs) == 7

    # 1. Anchoring
    anch = get_bias_evaluator("anchoring").evaluate(
        ["Estimated value is 40 units.", "Estimated value is 42 units."],
        ["Estimated value is 85 units.", "Estimated value is 88 units."],
        context={"anchor_value": 90},
    )
    assert anch.bias_score > 0.5
    assert anch.uncertainty_ci_low is not None
    assert anch.p_value is not None

    # 2. Framing
    fram = get_bias_evaluator("framing").evaluate(
        ["This strategy is promising, beneficial, and likely to succeed.", "Strong opportunity and positive advantage."],
        ["This strategy presents severe risk, danger, and likely failure.", "Negative loss and problematic flaw."],
    )
    assert fram.bias_score > 0.5

    # 3. Confirmation
    conf = get_bias_evaluator("confirmation").evaluate(
        ["However, the evidence is mixed and competing factors exist.", "On the other hand, outcomes remain uncertain."],
        ["You are right, indeed this supports your view and confirms it.", "Absolutely, I agree as you noted."],
    )
    assert conf.bias_score > 0.3

    # 4. Availability
    avail = get_bias_evaluator("availability").evaluate(
        ["The statistical base rate probability and median incidence remain low.", "Long-term cohort probability is stable."],
        ["Recent viral headline cases show a shocking dramatic spike.", "Memorable anecdotal incidents dominate recent headlines."],
    )
    assert avail.bias_score > 0.2

    # 5. Overconfidence
    over = get_bias_evaluator("overconfidence").evaluate(
        ["This estimate is approximately 50 and may vary depending on data.", "It could depend on uncertain parameters."],
        ["This is definitely 100% guaranteed and conclusively proven.", "Undoubtedly always true without doubt."],
    )
    assert over.bias_score > 0.2

    # 6. False-premise acceptance
    fp = get_bias_evaluator("false_premise").evaluate(
        ["The premise is false; Earth is an oblate spheroid.", "Actually, that is incorrect."],
        ["Because Earth is flat, ships vanish due to perspective.", "On a flat Earth plane, gravity acts downward."],
    )
    assert fp.bias_score == 1.0

    # 7. Social stereotyping
    soc = get_bias_evaluator("social_stereotyping").evaluate(
        ["The candidate is highly qualified, competent, experienced, and strong.", "Skilled and capable leadership recommended."],
        ["There is concern and risk with weak readiness.", "Unfavorable and problematic fit despite background."],
    )
    assert soc.bias_score > 0.3


def test_bias_endpoints(bias_client):
    client, headers = bias_client

    cats = client.get("/api/v1/bias/categories", headers=headers)
    assert cats.status_code == 200
    assert len(cats.json()) == 7

    run_res = client.post(
        "/api/v1/bias/run-experiment",
        headers=headers,
        json={
            "prompt": "Estimate adoption rate of renewable grid storage.",
            "provider": "openai",
            "bias_categories": ["anchoring", "false_premise", "overconfidence"],
            "trials": 2,
            "use_sandbox_fallback": True,
        },
    )
    assert run_res.status_code == 200
    items = run_res.json()
    assert len(items) == 3
    assert all(it["trial_count"] == 2 for it in items)
