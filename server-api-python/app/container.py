"""Composition root. Concrete integrations are constructed lazily so missing
credentials break only the endpoints that need them, not app startup.
"""

from __future__ import annotations

from pydantic import SecretStr

from app.core.config import Settings
from app.core.errors import ConfigurationError
from app.integrations.embedder import FastEmbedEmbedder
from app.integrations.groq_client import GroqLLMClient
from app.integrations.pinecone_store import PineconeVectorStore
from app.integrations.tavily_client import TavilySearchProvider
from app.services.budget_guard import BudgetGuard
from app.services.ingestion_service import IngestionService
from app.services.query_parser import QueryParser
from app.services.ranker import Ranker
from app.services.recommendation_service import RecommendationService
from app.services.synthesizer import Synthesizer


def _require_secret(secret: SecretStr | None, name: str) -> str:
    if secret is None or not secret.get_secret_value().strip():
        raise ConfigurationError(f"{name} is not configured")
    return secret.get_secret_value()


class Container:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.budget_guard = BudgetGuard(settings.tavily_monthly_credit_cap)

        self._embedder: FastEmbedEmbedder | None = None
        self._search: TavilySearchProvider | None = None
        self._llm: GroqLLMClient | None = None
        self._vector_store: PineconeVectorStore | None = None

        self._query_parser: QueryParser | None = None
        self._ingestion: IngestionService | None = None
        self._ranker: Ranker | None = None
        self._synthesizer: Synthesizer | None = None
        self._recommendation_service: RecommendationService | None = None

    @property
    def embedder(self) -> FastEmbedEmbedder:
        if self._embedder is None:
            self._embedder = FastEmbedEmbedder(
                model_name=self.settings.embedding_model,
                dimension=self.settings.embedding_dimension,
            )
        return self._embedder

    @property
    def search(self) -> TavilySearchProvider:
        if self._search is None:
            self._search = TavilySearchProvider(
                _require_secret(self.settings.tavily_api_key, "TAVILY_API_KEY"),
                timeout_seconds=self.settings.request_timeout_seconds,
                search_depth=self.settings.tavily_search_depth,
            )
        return self._search

    @property
    def llm(self) -> GroqLLMClient:
        if self._llm is None:
            self._llm = GroqLLMClient(
                _require_secret(self.settings.groq_api_key, "GROQ_API_KEY"),
                timeout_seconds=self.settings.groq_timeout_seconds,
                max_retries=self.settings.groq_max_retries,
            )
        return self._llm

    @property
    def vector_store(self) -> PineconeVectorStore:
        if self._vector_store is None:
            self._vector_store = PineconeVectorStore(
                _require_secret(self.settings.pinecone_api_key, "PINECONE_API_KEY"),
                index_name=self.settings.pinecone_index,
                namespace=self.settings.pinecone_namespace,
            )
        return self._vector_store

    @property
    def query_parser(self) -> QueryParser:
        if self._query_parser is None:
            self._query_parser = QueryParser(self.settings, self.llm)
        return self._query_parser

    @property
    def ingestion_service(self) -> IngestionService:
        if self._ingestion is None:
            self._ingestion = IngestionService(
                self.settings,
                search=self.search,
                llm=self.llm,
                embedder=self.embedder,
                vector_store=self.vector_store,
                budget_guard=self.budget_guard,
            )
        return self._ingestion

    @property
    def ranker(self) -> Ranker:
        if self._ranker is None:
            self._ranker = Ranker()
        return self._ranker

    @property
    def synthesizer(self) -> Synthesizer:
        if self._synthesizer is None:
            self._synthesizer = Synthesizer(self.settings, self.llm)
        return self._synthesizer

    @property
    def recommendation_service(self) -> RecommendationService:
        if self._recommendation_service is None:
            self._recommendation_service = RecommendationService(
                self.settings,
                query_parser=self.query_parser,
                embedder=self.embedder,
                vector_store=self.vector_store,
                ingestion_service=self.ingestion_service,
                ranker=self.ranker,
                synthesizer=self.synthesizer,
                budget_guard=self.budget_guard,
            )
        return self._recommendation_service

    async def aclose(self) -> None:
        if self._search is not None:
            await self._search.aclose()
        if self._llm is not None:
            await self._llm.aclose()
        if self._vector_store is not None:
            await self._vector_store.aclose()


def build_container(settings: Settings) -> Container:
    return Container(settings)
