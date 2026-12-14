"""Hybrid ranking, source alignment and real-backend composition without models."""

from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.retrievers import bm25, hybrid, vector
from evaluation.models import EvaluationQuestion, GoldEvidence
from evaluation.runner import evaluate_question


def result(ids, values=None):
    return (
        list(ids),
        [f"Evidence for {identifier}" for identifier in ids],
        list(values) if values is not None else [1.0] * len(ids),
        [{"source": f"{identifier}.pdf", "page": index}
         for identifier, index in zip(ids, [ord(i) for i in ids], strict=True)],
    )


def build(monkeypatch, lexical, semantic, limit=8):
    settings = SimpleNamespace(retrieval_results=limit)
    first = SimpleNamespace(search_with_ids=Mock(return_value=lexical))
    second = SimpleNamespace(search_with_ids=Mock(return_value=semantic))
    bm25_constructor = Mock(return_value=first)
    vector_constructor = Mock(return_value=second)
    monkeypatch.setattr(hybrid, "BM25Retriever", bm25_constructor)
    monkeypatch.setattr(hybrid, "VectorRetriever", vector_constructor)
    instance = hybrid.HybridRetriever(settings)
    bm25_constructor.assert_called_once_with(settings)
    vector_constructor.assert_called_once_with(settings)
    return instance, first, second


def test_overlap_uses_rank_not_raw_scores_and_preserves_sources(monkeypatch):
    lexical = result(["A", "B"], [999999.0, -9000.0])
    semantic = result(["B", "C"], [0.001, 999999999.0])
    before = deepcopy((lexical, semantic))
    instance, first, second = build(monkeypatch, lexical, semantic)

    ids, documents, scores, metadata = instance.search_with_ids("query")

    assert ids == ["B", "A", "C"]
    assert documents == ["Evidence for B", "Evidence for A", "Evidence for C"]
    assert scores == pytest.approx([1 / 62 + 1 / 61, 1 / 61, 1 / 62])
    assert metadata == [{"source": f"{i}.pdf", "page": ord(i)} for i in ids]
    first.search_with_ids.assert_called_once_with("query")
    second.search_with_ids.assert_called_once_with("query")
    assert (lexical, semantic) == before
    assert instance.search("query") == (documents, scores, metadata)


@pytest.mark.parametrize("limit", [1, 2, 8])
def test_final_limit_applies_after_fusion(monkeypatch, limit):
    instance, *_ = build(monkeypatch, result(["A", "B"]), result(["B", "C"]), limit)
    ids, documents, scores, metadata = instance.search_with_ids("query")
    assert ids == ["B", "A", "C"][:limit]
    assert len(ids) == len(documents) == len(scores) == len(metadata)


@pytest.mark.parametrize("lexical,semantic,expected", [
    ([], [], []), (["B", "A"], [], ["B", "A"]),
    ([], ["B", "A"], ["B", "A"]), (["B"], ["A"], ["A", "B"]),
])
def test_empty_sources_and_deterministic_ties(monkeypatch, lexical, semantic, expected):
    instance, *_ = build(monkeypatch, result(lexical), result(semantic))
    assert instance.search_with_ids("query")[0] == expected


def test_identical_text_with_different_ids_stays_distinct(monkeypatch):
    lexical, semantic = result(["A"]), result(["B"])
    lexical[1][0] = semantic[1][0] = "Identical evidence"
    instance, *_ = build(monkeypatch, lexical, semantic)
    ids, documents, _, metadata = instance.search_with_ids("query")
    assert ids == ["A", "B"]
    assert documents == ["Identical evidence", "Identical evidence"]
    assert [m["source"] for m in metadata] == ["A.pdf", "B.pdf"]


def test_repeated_search_does_not_accumulate_and_returns_metadata_copies(monkeypatch):
    lexical, semantic = result(["A"]), result(["A"])
    instance, *_ = build(monkeypatch, lexical, semantic)
    first = instance.search_with_ids("query")
    first[3][0]["source"] = "changed.pdf"
    second = instance.search_with_ids("query")
    assert second[2] == pytest.approx([2 / 61])
    assert second[3][0]["source"] == "A.pdf"
    assert lexical[3][0]["source"] == semantic[3][0]["source"] == "A.pdf"


@pytest.mark.parametrize("backend", [0, 1])
@pytest.mark.parametrize("field", [0, 1, 2, 3])
def test_rejects_misaligned_backend_results(monkeypatch, backend, field):
    payloads = [result(["A"]), result(["A"])]
    payloads[backend][field].clear()
    instance, *_ = build(monkeypatch, *payloads)
    with pytest.raises(RuntimeError, match="inconsistent result lengths"):
        instance.search("query")


@pytest.mark.parametrize("ids", [["A", "A"], [""], ["  "], [None], [1]])
def test_rejects_duplicate_or_invalid_ids(monkeypatch, ids):
    payload = (ids, ["text"] * len(ids), [0.1] * len(ids), [{} for _ in ids])
    instance, *_ = build(monkeypatch, payload, result([]))
    with pytest.raises(RuntimeError, match="chunk ID"):
        instance.search("query")


@pytest.mark.parametrize("field,replacement", [(1, None), (3, None)])
def test_rejects_invalid_payloads(monkeypatch, field, replacement):
    payload = result(["A"])
    payload[field][0] = replacement
    instance, *_ = build(monkeypatch, payload, result([]))
    with pytest.raises(RuntimeError, match="invalid chunk payload"):
        instance.search("query")


@pytest.mark.parametrize("field,replacement", [(1, "different text"), (3, {"source": "other.pdf"})])
def test_rejects_conflicting_payloads_for_shared_id(monkeypatch, field, replacement):
    lexical, semantic = result(["A"]), result(["A"])
    semantic[field][0] = replacement
    instance, *_ = build(monkeypatch, lexical, semantic)
    with pytest.raises(RuntimeError, match="Conflicting payloads"):
        instance.search("query")


def test_backend_failure_is_propagated(monkeypatch):
    instance, _, second = build(monkeypatch, result(["A"]), result(["A"]))
    error = RuntimeError("vector query failed")
    second.search_with_ids.side_effect = error
    with pytest.raises(RuntimeError) as caught:
        instance.search("query")
    assert caught.value is error


def test_real_bm25_and_vector_interfaces_compose_with_evaluation(monkeypatch, tmp_path):
    rows = [("A", "quartz mineral", {"source": "a.pdf", "page": 1}),
            ("B", "quartz mineral", {"source": "b.pdf", "page": 2}),
            ("C", "granite mineral", {"source": "c.pdf", "page": 3})]
    lookup = {i: (text, metadata) for i, text, metadata in rows}

    def get(*, offset, limit, include):
        selected = rows[offset:offset + limit]
        return {"ids": [r[0] for r in selected], "documents": [r[1] for r in selected],
                "metadatas": [dict(r[2]) for r in selected]}

    def query(*, query_texts, n_results, include):
        assert query_texts == ["quartz"] and n_results == 3
        ids = ["B", "C"]
        return {"ids": [ids], "documents": [[lookup[i][0] for i in ids]],
                "distances": [[0.1, 0.2]], "metadatas": [[dict(lookup[i][1]) for i in ids]]}

    collection = SimpleNamespace(count=lambda: len(rows), get=get, query=query)
    client = SimpleNamespace(get_collection=Mock(return_value=collection))
    monkeypatch.setattr(bm25.chromadb, "PersistentClient", Mock(return_value=client))
    monkeypatch.setattr(vector.embedding_functions, "SentenceTransformerEmbeddingFunction", Mock(return_value=object()))
    settings = SimpleNamespace(chroma_dir=tmp_path, collection_name="synthetic",
                               retrieval_results=3, embedding_model_name="unused")
    instance = hybrid.HybridRetriever(settings)
    assert instance.search_with_ids("quartz")[0] == ["B", "A", "C"]
    question = EvaluationQuestion("synthetic", "topic", "quartz",
                                  (GoldEvidence("b.pdf", (2,), ("quartz",)),))
    evaluated = evaluate_question(question, instance)
    assert evaluated.first_evidence_rank == 1 and evaluated.reciprocal_rank == 1.0
