from __future__ import annotations

from backend.agents.architect.agent import ArchitectAgent
from backend.agents.coder.agent import CoderAgent
from backend.agents.doc_agent.agent import DocAgent
from backend.agents.indexer.agent import IndexerAgent
from backend.agents.reviewer.agent import ReviewerAgent
from backend.config import settings
from backend.connectors.openrouter.client import OpenRouterClient
from backend.connectors.pagindex.client import PagindexClient
from backend.memory.service import MemoryService
from backend.memory.sqlite_store import SQLiteStore
from backend.memory.vector_store import VectorStore
from backend.orchestrator.engine import OrchestratorEngine


def build_engine() -> OrchestratorEngine:
    memory = MemoryService(
        sqlite_store=SQLiteStore(settings.sqlite_path),
        vector_store=VectorStore(settings.qdrant_url, settings.qdrant_collection),
    )
    llm = OpenRouterClient(
        base_url=settings.openrouter_base_url,
        api_key=settings.openrouter_api_key,
        model=settings.llm_model,
    )
    indexer = IndexerAgent(
        memory=memory,
        pagindex=PagindexClient(
            api_key=settings.pageindex_api_key,
            base_url=settings.pageindex_base_url,
        ),
    )
    architect = ArchitectAgent(memory=memory)
    coder = CoderAgent(llm=llm)
    reviewer = ReviewerAgent()
    doc_agent = DocAgent()
    return OrchestratorEngine(
        memory=memory,
        indexer=indexer,
        architect=architect,
        coder=coder,
        reviewer=reviewer,
        doc_agent=doc_agent,
    )
