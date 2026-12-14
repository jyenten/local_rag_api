# Hybrid retrieval — DEV/RANDOM measurement, 2026-12-14

[Česky](../cs/HYBRID_EVALUATION_2026_12_14.md) · [Implementation and code examples](HYBRID_RETRIEVAL.md)

## Result and decision

Measurement under the [existing roadmap anchor](ROADMAP.md#en-current-development-focus) is complete. RRF hybrid is a functional compromise, not a universally better retriever. Vector has the best DEV MRR; BM25 has the best RANDOM MRR. Hybrid matches the best Hit@8 on both sets but is slower. It remains a separate offline-evaluation option; these measurements do not authorize changing the default HTTP pipeline or waiving security findings.

| Dataset | Retriever | MRR | Hit@1 | Hit@3 | Hit@5 | Hit@8 | Mean ms | P50 ms | P95 ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DEV | bm25 | 0.7171 | 60% | 80% | 85% | 90% | 8.82 | 8.66 | 12.34 |
| DEV | vector | 0.8321 | 75% | 90% | 90% | 95% | 13.22 | 12.98 | 16.41 |
| DEV | hybrid | 0.7875 | 70% | 90% | 95% | 95% | 24.93 | 23.15 | 32.57 |
| RANDOM | bm25 | 0.8133 | 72% | 92% | 92% | 92% | 10.68 | 10.02 | 17.36 |
| RANDOM | vector | 0.6050 | 44% | 72% | 80% | 84% | 13.46 | 13.29 | 16.21 |
| RANDOM | hybrid | 0.7780 | 68% | 84% | 92% | 92% | 26.44 | 25.93 | 31.94 |

MRR measures the rank of the first matching evidence: first place contributes 1, second 1/2, and a miss zero. Hit@8 means matching evidence occurs in the first eight results. Hybrid achieves 19/20 DEV and 23/25 RANDOM hits. These are retrieval metrics, not generated-answer accuracy.

Against BM25, hybrid improves reciprocal rank on 5 DEV questions and worsens 1; on RANDOM it improves 2 and worsens 4. Against Vector, it improves 2 DEV questions and worsens 3; on RANDOM it improves 11 and worsens none. Other cases tie. RRF can help the weaker retriever while moving a stronger retriever's correct result lower.

Further evaluation should start from concrete DEV failures. RANDOM checks robustness; no new weights or parameters were selected from its results. TEST was not evaluated. Ranking code, k=60, limit 8, gold evidence and original histories were unchanged during measurement.

## Protocol

- Retrieval implementation: `eb1974f9696d59537d9654cadcb6de2edc0c668c`. The separately published driver is `scripts/benchmark_retrieval.py`, identified by its own SHA-256 in the summary. It was added for measurement, so raw EvaluationRun records say `git_dirty=true`; this does not mean original worktrees were modified.
- One `ospf` collection: 2,426 chunks from the three current PDFs (618/1,423/385). The archived PDF is not indexed. All 11 index-file hashes matched before/after copying and the original files remained unchanged after measurement. Queries used only an isolated copy.
- DEV has 20 questions and RANDOM 25. Dataset SHA-256, three PDF hashes, index fingerprint, configuration and package versions are in the [summary](../experiments/2026-12-14-hybrid/summary.json). Exact original ingest parameters were not independently recorded; a fixed snapshot supports this comparison but not an automatically identical rebuild.
- `all-MiniLM-L6-v2`, local revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`, 384 dimensions, CPU, normalize_embeddings=False. CPU matches the project's default Chroma wrapper; this is not a GPU benchmark. Five sampled stored texts reproduced vectors with maximum absolute error approximately 8.29e-8 and minimum cosine similarity 0.99999996.
- The already cached local snapshot was loaded directly and registered under the existing Chroma alias. This avoided network initialization, which initially failed due to missing socksio in the proxy environment. No downloads or installations occurred and inference configuration stayed unchanged.
- Each retriever first warmed up on all 45 questions, followed by three full measured passes with rotated strategy order. First matching-evidence ranks and quality metrics were identical across repeats; complete chunk-ID ordering was not recorded.
- Timing covers only `search()`: CPU query embedding, database work and applicable BM25/RRF work. It excludes model load, BM25 initialization, warmup, HTTP and answer generation. Per-retriever table values pool 60 measured DEV calls and 75 RANDOM calls; mean is arithmetic mean, P50 median and P95 nearest-rank percentile.
- Three repeats are not three independent question sets. This small corpus and 20/25 questions do not establish general superiority or statistical significance; other applications can affect latency.

## Reproduction and code explanation

Prepare a stable index copy and an existing local snapshot of the same model. Set `$IndexSnapshot`, `$EmbeddingSnapshot` and a new `$NewOutputDir`; the output directory must not already exist. From `rag_api_project/`:

```powershell
python -m scripts.benchmark_retrieval `
    --index-dir $IndexSnapshot `
    --embedding-snapshot $EmbeddingSnapshot `
    --output-dir $NewOutputDir `
    --source-commit eb1974f9696d59537d9654cadcb6de2edc0c668c `
    --repeats 3
```

`--source-commit` identifies this experiment's retrieval implementation; the driver has its own SHA-256. The script holds settings and index fixed, loads only DEV/RANDOM and reuses `evaluate_dataset` and `TimedRetriever`. Each raw run preserves question IDs, evidence ranks, reciprocal ranks, aggregates and timings. It does not overwrite existing CLI history and refuses an existing output directory.

[Summary and provenance](../experiments/2026-12-14-hybrid/summary.json) · [CSV](../experiments/2026-12-14-hybrid/comparison.csv) · [18 complete JSONL runs](../experiments/2026-12-14-hybrid/runs.jsonl). Artifacts contain no chunk text, PDFs or model weights. Existing baselines were preserved.

## Concrete DEV cases for follow-up

| Question ID | BM25 first matching evidence | Vector | Hybrid |
|---|---:|---:|---:|
| ospf_dev_001 | 2 | 2 | 3 |
| routing_dev_001 | 7 | 1 | 3 |
| nat_dev_001 | not found in top 8 | 1 | 3 |

These rank regressions were measured. Chunk-level causes require further DEV analysis; agreement between retrievers is not evidence of factual correctness. The full project suite after adding the driver and four CLI guard cases reported **291 passed, 1 skipped in 13.22s**.
