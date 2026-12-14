from app.config import Settings
from app.retrievers.bm25 import BM25Retriever, Metadata
from app.retrievers.vector import VectorRetriever


def rrf_contribution(rank: int, k: int = 60) -> float:
    return 1 / (k + rank)


def fuse_rankings(
    bm25_docs: list[str],
    vector_docs: list[str],
) -> list[str]:
    scores = _rrf_scores(bm25_docs, vector_docs)
    return sorted(scores, key=lambda doc_id: (-scores[doc_id], doc_id))


def _rrf_scores(
    bm25_docs: list[str],
    vector_docs: list[str],
) -> dict[str, float]:
    scores: dict[str, float] = {}
    for ranking in (bm25_docs, vector_docs):
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + rrf_contribution(rank)
    return scores


class HybridRetriever:
    """Fuse chunk-ID rankings; returned values are RRF scores, higher is better."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.bm25 = BM25Retriever(settings)
        self.vector = VectorRetriever(settings)

    def search_with_ids(
        self, question: str,
    ) -> tuple[list[str], list[str], list[float], list[Metadata]]:
        payloads: dict[str, tuple[str, Metadata]] = {}
        rankings: list[list[str]] = []

        for retriever in (self.bm25, self.vector):
            ids, documents, values, metadatas = retriever.search_with_ids(question)
            if not len(ids) == len(documents) == len(values) == len(metadatas):
                raise RuntimeError("Retriever returned inconsistent result lengths.")

            seen: set[str] = set()
            for doc_id, document, metadata in zip(ids, documents, metadatas, strict=True):
                if not isinstance(doc_id, str) or not doc_id.strip():
                    raise RuntimeError("Retriever returned an invalid chunk ID.")
                if doc_id in seen:
                    raise RuntimeError("Retriever returned duplicate chunk IDs.")
                seen.add(doc_id)
                if not isinstance(document, str) or not isinstance(metadata, dict):
                    raise RuntimeError("Retriever returned an invalid chunk payload.")
                payload = (document, dict(metadata))
                if doc_id in payloads and payloads[doc_id] != payload:
                    raise RuntimeError(f"Conflicting payloads for chunk ID: {doc_id}")
                payloads[doc_id] = payload
            rankings.append(ids)

        scores = _rrf_scores(*rankings)
        ranked_ids = sorted(scores, key=lambda doc_id: (-scores[doc_id], doc_id))
        top_ids = ranked_ids[:self.settings.retrieval_results]
        return (
            top_ids,
            [payloads[doc_id][0] for doc_id in top_ids],
            [scores[doc_id] for doc_id in top_ids],
            [dict(payloads[doc_id][1]) for doc_id in top_ids],
        )

    def search(
        self, question: str,
    ) -> tuple[list[str], list[float], list[Metadata]]:
        _, documents, scores, metadatas = self.search_with_ids(question)
        return documents, scores, metadatas
