from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.auth import Role
from app.models.experiment import LLMModel

DEFAULT_ROLES = [
    {
        "name": "admin",
        "description": "Full platform administration, model configuration, and audit access.",
        "permissions": {"experiments": ["read", "write", "run", "delete"], "admin": True},
    },
    {
        "name": "researcher",
        "description": "Create and run experiments, annotate claims, and export reports.",
        "permissions": {"experiments": ["read", "write", "run"], "admin": False},
    },
    {
        "name": "viewer",
        "description": "Read-only access to shared experiments, analytics, and reports.",
        "permissions": {"experiments": ["read"], "admin": False},
    },
]

DEFAULT_MODELS = [
    {
        "provider": "openai",
        "model_name": "gpt-4o-mini",
        "display_name": "GPT-4o Mini",
        "default_params": {"temperature": 0.2, "max_tokens": 1024},
        "cost_per_1k_input_tokens": 0.00015,
        "cost_per_1k_output_tokens": 0.0006,
    },
    {
        "provider": "gemini",
        "model_name": "gemini-2.5-flash",
        "display_name": "Gemini 2.5 Flash",
        "default_params": {"temperature": 0.2, "max_tokens": 1024},
        "cost_per_1k_input_tokens": 0.00015,
        "cost_per_1k_output_tokens": 0.0006,
    },
    {
        "provider": "llama",
        "model_name": "llama-3.3-70b-versatile",
        "display_name": "Llama 3.3 70B",
        "default_params": {"temperature": 0.2, "max_tokens": 1024},
        "cost_per_1k_input_tokens": 0.00059,
        "cost_per_1k_output_tokens": 0.00079,
    },
]


def seed_reference_data(db: Session, commit: bool = True) -> None:
    """Idempotently seed default RBAC roles and registered LLM model definitions."""
    for role_data in DEFAULT_ROLES:
        exists = db.scalar(select(Role).where(Role.name == role_data["name"]))
        if not exists:
            db.add(Role(**role_data))

    for model_data in DEFAULT_MODELS:
        exists = db.scalar(
            select(LLMModel).where(
                LLMModel.provider == model_data["provider"],
                LLMModel.model_name == model_data["model_name"],
            )
        )
        if not exists:
            db.add(LLMModel(**model_data))

    if commit:
        db.commit()
    else:
        db.flush()
