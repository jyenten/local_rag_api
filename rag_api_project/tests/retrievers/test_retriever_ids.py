"""ID alignment and compatibility checks using synthetic storage."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from app.retrievers import bm25, vector


@pytest.mark.parametrize("backend", ["bm25", "vector"])
@pytest.mark.parametrize("question,limit,expected", [
    ("quartz", 2, ["A", "Z"]),
    ("quartz", 1, ["A"]),
    ("sapphire", 2, []),
])
def test_ids_remain_aligned_and_search_stays_compatible(
    monkeypatch, tmp_path, backend, question, limit, expected
):
    # Duplicate texts must retain distinct IDs and metadata.
    rows = [("Z", "quartz mineral", {"source": "z.txt", "page": 9}),
            ("A", "quartz mineral", {"source": "a.txt", "page": 3})]
    rows += [(f"noise-{i}", "granite mineral",
              {"source": "noise.txt", "page": i + 10}) for i in range(8)]
    by_id = {identifier: (text, metadata)
             for identifier, text, metadata in rows}

    def get(*, offset, limit, include):
        page = rows[offset:offset + limit]
        return {"ids": [r[0] for r in page],
                "documents": [r[1] for r in page],
                "metadatas": [dict(r[2]) for r in page]}

    def query(*, query_texts, n_results, include):
        ids = ["A", "Z"][:n_results] if query_texts == ["quartz"] else []
        return {"ids": [ids],
                "documents": [[by_id[i][0] for i in ids]],
                "distances": [[{"A": 0.1, "Z": 0.2}[i] for i in ids]],
                "metadatas": [[dict(by_id[i][1]) for i in ids]]}

    collection = SimpleNamespace(
        count=lambda: len(rows), get=get, query=Mock(side_effect=query)
    )
    client = SimpleNamespace(get_collection=Mock(return_value=collection))
    module = bm25 if backend == "bm25" else vector
    monkeypatch.setattr(
        module.chromadb, "PersistentClient", Mock(return_value=client)
    )
    if backend == "vector":
        monkeypatch.setattr(
            vector.embedding_functions,
            "SentenceTransformerEmbeddingFunction",
            Mock(return_value=object()),
        )
    settings = SimpleNamespace(
        chroma_dir=tmp_path, collection_name="synthetic",
        retrieval_results=limit, embedding_model_name="unused"
    )
    cls = bm25.BM25Retriever if backend == "bm25" else vector.VectorRetriever
    retriever = cls(settings)
    ids, documents, values, metadatas = retriever.search_with_ids(question)

    assert ids == expected
    assert len(ids) == len(documents) == len(values) == len(metadatas)
    for identifier, text, value, metadata in zip(
        ids, documents, values, metadatas, strict=True
    ):
        assert (text, metadata) == by_id[identifier]
        assert isinstance(value, float)
        if backend == "vector":
            assert value == {"A": 0.1, "Z": 0.2}[identifier]
    assert retriever.search(question) == (documents, values, metadatas)
