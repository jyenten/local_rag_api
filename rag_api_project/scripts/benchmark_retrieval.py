"""Offline DEV/RANDOM comparison against an explicitly supplied index snapshot."""

import argparse
from dataclasses import asdict, replace
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import platform
import re
from statistics import fmean, median
from time import perf_counter


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index-dir", type=Path, required=True)
    parser.add_argument("--embedding-snapshot", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    if re.fullmatch(r"[0-9a-f]{40}", args.source_commit) is None:
        parser.error("--source-commit must be a full Git SHA")
    if not (args.index_dir / "chroma.sqlite3").is_file():
        parser.error("--index-dir must contain a prepared Chroma snapshot")
    if not (args.embedding_snapshot / "modules.json").is_file():
        parser.error("--embedding-snapshot must contain a complete local model")
    if args.output_dir.exists():
        parser.error("--output-dir must be new; existing results are never overwritten")

    os.environ.update({"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
                       "HF_HUB_DISABLE_TELEMETRY": "1", "ANONYMIZED_TELEMETRY": "false"})
    import numpy as np
    from sentence_transformers import SentenceTransformer
    from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
    from app.config import Settings
    from app.retrievers.bm25 import BM25Retriever
    from app.retrievers.vector import VectorRetriever
    from app.retrievers.hybrid import HybridRetriever
    from evaluation.dataset import calculate_dataset_hash, load_dataset
    from evaluation.latency import TimedRetriever
    from evaluation.models import RetrievalConfig
    from evaluation.runner import evaluate_dataset

    args.output_dir.mkdir(parents=True)
    start = perf_counter()
    model = SentenceTransformer(str(args.embedding_snapshot), device="cpu", local_files_only=True)
    # Keep the existing Chroma alias/config while using already cached weights offline.
    SentenceTransformerEmbeddingFunction.models["all-MiniLM-L6-v2"] = model
    model_load_s = perf_counter() - start
    settings = Settings(_env_file=None, chroma_dir=args.index_dir)
    constructors = {"bm25": BM25Retriever, "vector": VectorRetriever, "hybrid": HybridRetriever}
    retrievers, initialization_s = {}, {}
    for name, constructor in constructors.items():
        start = perf_counter()
        retrievers[name] = constructor(settings)
        initialization_s[name] = perf_counter() - start

    collection = retrievers["vector"].collection
    sample = collection.get(limit=5, include=["documents", "embeddings"])
    stored = np.asarray(sample["embeddings"])
    encoded = model.encode(sample["documents"], convert_to_numpy=True, normalize_embeddings=False)
    max_abs_error = float(np.max(np.abs(stored - encoded)))
    if max_abs_error >= 1e-4:
        raise RuntimeError("Local embedding snapshot does not reproduce sampled index vectors")

    project = Path(__file__).resolve().parents[1]
    dataset_paths = {name: project / "eval" / f"{name}_questions.json" for name in ("dev", "random")}
    datasets = {name: load_dataset(path) for name, path in dataset_paths.items()}
    config = RetrievalConfig(settings.collection_name, settings.embedding_model_name, settings.retrieval_results)
    metadata = {
        "retrieval_implementation_commit": args.source_commit,
        "driver_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "driver_uncommitted_at_measurement": True,
        "platform": platform.platform(), "python": platform.python_version(),
        "packages": {p: importlib.metadata.version(p) for p in ("chromadb", "sentence-transformers", "transformers", "torch", "rank-bm25", "numpy")},
        "collection": collection.name, "chunk_count": collection.count(),
        "embedding_revision": args.embedding_snapshot.name,
        "embedding_config": retrievers["vector"].embedding_function.get_config(),
        "embedding_dimension": stored.shape[1], "embedding_samples": len(sample["ids"]),
        "embedding_max_abs_error": max_abs_error, "model_load_s": model_load_s,
        "retriever_initialization_s": initialization_s,
        "retrieval_config": asdict(config),
        "datasets": {n: {"questions": len(q), "sha256": calculate_dataset_hash(dataset_paths[n])} for n, q in datasets.items()},
        "repeats": args.repeats, "warmup": "one full DEV and RANDOM pass per strategy",
        "timing": "search only; CPU embeddings; initialization and warmup excluded",
    }
    print(json.dumps({"chunks": metadata["chunk_count"], "datasets": metadata["datasets"], "device": metadata["embedding_config"]["device"]}), flush=True)
    for name, retriever in retrievers.items():
        for questions in datasets.values():
            for question in questions:
                retriever.search(question.question)
        print(f"Warmup complete: {name}", flush=True)

    runs, latency_samples = [], {(n, d): [] for n in retrievers for d in datasets}
    names = list(retrievers)
    for repeat in range(args.repeats):
        order = names[repeat % len(names):] + names[:repeat % len(names)]
        for name in order:
            for dataset, questions in datasets.items():
                timed = TimedRetriever(retrievers[name])
                run = evaluate_dataset(questions, timed, dataset=dataset,
                    dataset_hash=calculate_dataset_hash(dataset_paths[dataset]),
                    retrieval_config=config, git_commit=args.source_commit,
                    git_dirty=True)
                run = replace(run, latency=timed.metrics())
                record = {"strategy": name, "repeat": repeat + 1, "run": asdict(run),
                          "latency_samples_ms": timed.latencies_ms}
                runs.append(record)
                latency_samples[(name, dataset)].extend(timed.latencies_ms)
                path = args.output_dir / f"{name}-{dataset}-{repeat + 1}.json"
                path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
                print(f"{name}/{dataset} {repeat + 1}/{args.repeats}: MRR={run.metrics.mrr:.4f}, mean={run.latency.mean_ms:.2f}ms", flush=True)

    summaries = []
    for name in names:
        for dataset in datasets:
            matching = [r for r in runs if r["strategy"] == name and r["run"]["dataset"] == dataset]
            first = matching[0]["run"]
            stable = all(r["run"]["questions"] == first["questions"] for r in matching)
            values = sorted(latency_samples[(name, dataset)])
            summaries.append({"strategy": name, "dataset": dataset,
                "metrics": first["metrics"], "questions": first["question_count"],
                "quality_stable_across_repeats": stable,
                "latency": {"samples": len(values), "mean_ms": fmean(values),
                            "p50_ms": median(values), "p95_ms": values[math.ceil(0.95 * len(values)) - 1]}})
    report = {"metadata": metadata, "summary": summaries}
    (args.output_dir / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if not all(r["quality_stable_across_repeats"] for r in summaries):
        raise RuntimeError("Rankings varied between repeats; inspect individual runs")
    print(json.dumps(summaries), flush=True)


if __name__ == "__main__":
    main()
