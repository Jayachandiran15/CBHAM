from dataclasses import dataclass
import re
from typing import Any, Dict, List, Optional
import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from app.core.config import settings
from app.engines.hallucination.corpus import (
    CURATED_EVIDENCE_CORPUS,
    CuratedDocument,
    sanitize_external_text,
)
from app.engines.hallucination.embeddings import EMBEDDING_DIM, EmbeddingEngine


@dataclass
class RetrievedPassage:
    point_id: str
    doc_id: str
    title: str
    url: str
    domain: str
    reliability_tier: str
    passage_text: str
    retrieval_score: float
    rerank_score: float


def _lexical_tokens(text: str) -> set[str]:
    return {
        tok
        for tok in re.findall(r"[a-z0-9]+", (text or "").lower())
        if len(tok) > 2
    }


class QdrantEvidenceStore:
    """Qdrant-backed semantic evidence index with hybrid lexical reranking."""

    def __init__(
        self,
        collection_name: Optional[str] = None,
        in_memory: bool = False,
    ) -> None:
        self.collection_name = collection_name or settings.QDRANT_COLLECTION
        self.embedder = EmbeddingEngine(dim=EMBEDDING_DIM)
        if in_memory:
            self.client = QdrantClient(":memory:")
        elif settings.QDRANT_URL:
            self.client = QdrantClient(
                url=settings.QDRANT_URL,
                api_key=settings.QDRANT_API_KEY or None,
                timeout=15.0,
            )
        else:
            self.client = QdrantClient(path=settings.QDRANT_LOCAL_PATH)

        self._ensure_collection_and_seed()

    def _ensure_collection_and_seed(self) -> None:
        collections = [c.name for c in self.client.get_collections().collections]
        if self.collection_name not in collections:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=EMBEDDING_DIM, distance=Distance.COSINE),
            )
            self.index_documents(CURATED_EVIDENCE_CORPUS)
        else:
            info = self.client.get_collection(self.collection_name)
            if (info.points_count or 0) == 0:
                self.index_documents(CURATED_EVIDENCE_CORPUS)

    def index_documents(self, docs: List[CuratedDocument]) -> int:
        if not docs:
            return 0
        passages = [sanitize_external_text(d.passage) for d in docs]
        vectors = self.embedder.embed(passages)
        points = []
        for doc, passage, vec in zip(docs, passages, vectors):
            point_uuid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"cbham:{doc.doc_id}"))
            points.append(
                PointStruct(
                    id=point_uuid,
                    vector=vec,
                    payload={
                        "doc_id": doc.doc_id,
                        "title": doc.title,
                        "url": doc.url,
                        "domain": doc.domain,
                        "reliability_tier": doc.reliability_tier,
                        "passage_text": passage,
                    },
                )
            )
        self.client.upsert(collection_name=self.collection_name, points=points)
        return len(points)

    def retrieve(self, claim_text: str, top_k: int = 3) -> List[RetrievedPassage]:
        query_vec = self.embedder.embed_one(claim_text)
        response = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vec,
            limit=max(top_k * 2, 5),
        )
        claim_tokens = _lexical_tokens(claim_text)
        candidates: List[RetrievedPassage] = []

        for hit in response.points:
            payload: Dict[str, Any] = hit.payload or {}
            passage_text = str(payload.get("passage_text", ""))
            passage_tokens = _lexical_tokens(passage_text)
            overlap = (
                len(claim_tokens & passage_tokens) / max(1, len(claim_tokens))
            )
            vector_score = float(hit.score or 0.0)
            rerank_score = round(0.6 * vector_score + 0.4 * overlap, 4)

            candidates.append(
                RetrievedPassage(
                    point_id=str(hit.id),
                    doc_id=str(payload.get("doc_id", "")),
                    title=str(payload.get("title", "Unknown Source")),
                    url=str(payload.get("url", "")),
                    domain=str(payload.get("domain", "")),
                    reliability_tier=str(payload.get("reliability_tier", "curated")),
                    passage_text=passage_text,
                    retrieval_score=round(vector_score, 4),
                    rerank_score=rerank_score,
                )
            )

        candidates.sort(key=lambda item: item.rerank_score, reverse=True)
        return candidates[:top_k]

    def list_all(self, limit: int = 50) -> List[Dict[str, Any]]:
        points, _ = self.client.scroll(
            collection_name=self.collection_name,
            limit=limit,
            with_payload=True,
            with_vectors=False,
        )
        return [
            {"point_id": str(p.id), **(p.payload or {})}
            for p in points
        ]
