"""Contract tests for reciprocal rank fusion; no external services required."""

import pytest

from app.retrievers.hybrid import fuse_rankings, rrf_contribution


@pytest.mark.parametrize(
    ("rank", "kwargs", "expected"),
    [
        (1, {}, 1 / 61),
        (2, {}, 1 / 62),
        (1, {"k": 10}, 1 / 11),
    ],
)
def test_rrf_contribution_uses_one_based_rank_and_default_or_custom_k(
    rank, kwargs, expected
):
    assert rrf_contribution(rank, **kwargs) == pytest.approx(expected)


def test_fuse_rankings_both_empty():
    assert fuse_rankings([], []) == []


def test_fuse_rankings_either_source_alone_preserves_rank_order():
    ranking = ["Z", "A", "M"]

    assert fuse_rankings(ranking, []) == ranking
    assert fuse_rankings([], ranking) == ranking


def test_fuse_rankings_rewards_overlap():
    assert fuse_rankings(["A", "B"], ["B", "C"]) == ["B", "A", "C"]


def test_fuse_rankings_breaks_equal_scores_by_document_id():
    assert fuse_rankings(["B", "A"], ["A", "B"]) == ["A", "B"]


def test_fuse_rankings_does_not_mutate_input_lists():
    bm25_docs = ["C", "A", "D"]
    vector_docs = ["B", "D", "A"]
    original_bm25 = bm25_docs.copy()
    original_vector = vector_docs.copy()

    fuse_rankings(bm25_docs, vector_docs)

    assert bm25_docs == original_bm25
    assert vector_docs == original_vector


def test_fuse_rankings_preserves_union_and_emits_shared_chunks_once():
    result = fuse_rankings(["A", "B", "D"], ["C", "D", "B", "E"])

    assert set(result) == {"A", "B", "C", "D", "E"}
    assert len(result) == 5
    assert result.count("B") == 1
    assert result.count("D") == 1


def test_fuse_rankings_is_symmetric_when_sources_are_swapped():
    bm25_docs = ["Z", "A", "C", "F"]
    vector_docs = ["B", "C", "Z", "D"]

    assert fuse_rankings(bm25_docs, vector_docs) == fuse_rankings(
        vector_docs, bm25_docs
    )
