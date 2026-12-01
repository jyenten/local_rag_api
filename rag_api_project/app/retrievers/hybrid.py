def rrf_contribution(rank: int, k: int = 60) -> float:
    return 1 / (k + rank)


def fuse_rankings(
    bm25_docs: list[str],
    vector_docs: list[str],
) -> list[str]:

    scores = {}

    for rank, doc_id in enumerate(bm25_docs, start=1):
        scores[doc_id] = scores.get(doc_id, 0) + rrf_contribution(rank)


    for rank, doc_id in enumerate(vector_docs, start=1):
        scores[doc_id] = scores.get(doc_id, 0) + rrf_contribution(rank)


    ranked_doc_ids = sorted(
        scores,
        key=lambda doc_id: (-scores[doc_id], doc_id),
    )


    return(ranked_doc_ids)