from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import SecretStr

from app.core.config import Settings
from app.services.budget_guard import BudgetGuard
from tests.fakes import FakeEmbedder, InMemoryVectorStore

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def load_fixture(name: str) -> Any:
    return json.loads((FIXTURES_DIR / name).read_text(encoding="utf-8"))


@pytest.fixture
def test_settings() -> Settings:
    return Settings(
        environment="test",
        groq_api_key=SecretStr("test-groq-key"),
        tavily_api_key=SecretStr("test-tavily-key"),
        pinecone_api_key=SecretStr("test-pinecone-key"),
        preload_embedding_model=False,
        tavily_monthly_credit_cap=100,
        min_similarity=0.0,
        min_good_hits=3,
        context_limit=6,
        retrieval_top_k=15,
    )


@pytest.fixture
def fake_embedder() -> FakeEmbedder:
    return FakeEmbedder()


@pytest.fixture
def memory_store() -> InMemoryVectorStore:
    return InMemoryVectorStore()


@pytest.fixture
def budget_guard() -> BudgetGuard:
    return BudgetGuard(monthly_cap=100)
