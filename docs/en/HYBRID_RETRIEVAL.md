# Hybrid retrieval: BM25 + Vector + RRF

[Česky](../cs/HYBRID_RETRIEVAL.md) · [Documentation](../README.md)

This implements the retrieval and CLI part of the milestone defined by the [roadmap anchor](ROADMAP.md#en-current-development-focus). Controlled DEV/RANDOM measurement against preserved baselines follows. The original goals, ordering and acceptance criteria remain unchanged.

## How the code works

`app/retrievers/hybrid.py` defines `HybridRetriever`. It constructs the existing BM25 and Vector retrievers with the same collection settings. Both expose ordered results through `search_with_ids()`. Chunks are joined by ID; identical text on different pages must not collapse into one source.

RRF uses one-based ranks and a contribution of `1 / (60 + rank)`. Each ranking adds its contribution:

```python
scores = {}
for ranking in (bm25_docs, vector_docs):
    for rank, doc_id in enumerate(ranking, start=1):
        scores[doc_id] = scores.get(doc_id, 0.0) + rrf_contribution(rank)
```

`scores.get(doc_id, 0.0)` retrieves the previous score or zero. Addition preserves the first retriever's contribution; assigning only `contribution` would overwrite it on a second occurrence. Raw BM25 scores and Chroma distances are not added because their meanings and scales differ.

```python
from app.retrievers.hybrid import fuse_rankings

assert fuse_rankings(["A", "B"], ["B", "C"]) == ["B", "A", "C"]
```

B receives `1/62 + 1/61`, A receives `1/61`, C receives `1/62`. Higher totals rank first; ties use ascending ID. Each source uses the existing `retrieval_results` limit, and the fused list is truncated to that limit again. The RRF constant remains 60.

## Interface and source integrity

- `search_with_ids(question)` returns four aligned lists: IDs, texts, RRF scores and metadata.
- `search(question)` preserves the shared three-list interface: texts, RRF scores and metadata. Its values are higher-is-better scores, not distances.
- Metadata is copied. Repeated searches do not carry over earlier scores.
- Misaligned lengths, invalid/empty IDs, duplicates within one ranking and conflicting text/metadata for a shared ID raise errors. A shared ID across the two sources is expected and receives both contributions.
- Keep the index unchanged during measurement: BM25 snapshots the corpus at initialization while Vector queries the collection. Conflict detection does not replace an immutable index snapshot.

## Evaluation CLI

From `rag_api_project/` on a branch containing this change:

```powershell
python -m scripts.evaluate_retrieval --retriever hybrid --dataset dev
python -m scripts.evaluate_retrieval --retriever hybrid --dataset random
```

These commands write `eval/results/dev_hybrid_runs.jsonl` and `eval/results/random_hybrid_runs.jsonl`, retaining at most 10 runs per file. Existing BM25/Vector histories are not overwritten. Existing Git provenance, dataset hashes, configuration, MRR/Hit@K and latency recording are reused. See the [evaluation guide](EVALUATION.md) for controlled comparisons. TEST remains unavailable in this CLI. HTTP `/ask` is not switched to hybrid by this change.

## Observed validation

- Focused RRF, hybrid-retriever and CLI tests: **60 passed in 1.35s**.
- Full suite: **287 passed, 1 skipped in 12.52s**, offline Windows/Python 3.11 with no package installation. The skip is unavailable symlink creation.
- Regressions cover rank-based fusion regardless of raw score magnitude, ID overlap, empty sources, limits, metadata preservation, invalid payloads and backend failures. An integration case composes the real BM25, Vector and Hybrid classes with fake storage and the evaluation runner without initializing a model.
- CLI history and latency persistence are also tested for `hybrid` on both datasets using synthetic fixtures.

**Real-corpus DEV/RANDOM measurement was not run in this step.** No improved MRR or latency is claimed. The commands above prepare the next step; no ingest or gold-evidence changes were performed. ChromaDB/orjson security findings and integration approval remain tracked separately in PR #23.


## Subsequent real measurement — 2026-12-14

The implementation step above was followed by [completed DEV/RANDOM measurement](HYBRID_EVALUATION_2026_12_14.md): Vector has the best DEV MRR, BM25 the best RANDOM MRR, and Hybrid matches the best Hit@8 on both sets. Details, limitations and the reproduction driver are in the report.
