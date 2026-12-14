# Branch audit and continuation baseline — 2026-12-14

[Česky](../cs/BRANCH_AUDIT_2026_12_14.md) · [Documentation](../README.md)

## Decision

The selected RAG baseline is `c18999a` from `review/main-sync-20261201-194704`. It contains the then-current GitHub `main` (`1dfbaff`) plus 16 commits covering ID-aware retriever interfaces, RRF helpers and tests, the Linux lock and build/CI work. The existing clean local `review/locked-rag-20261202-142227` pointed to the same commit. In contrast, the local `review/main-sync-20261201-194704` still pointed to older `2e5386a`; identical local and remote names do not establish identical content.

At the owner's explicit request, results are integrated directly into GitHub. [PR #23](https://github.com/jyenten/local_rag_api/pull/23) now also incorporates the verified citation repair from [PR #21](https://github.com/jyenten/local_rag_api/pull/21), commit `44d84f9`. This does not add a completed hybrid retriever or change the architecture. This document does not claim that the PR has been merged into `main`.

## Coverage and validation

Live inspection covered all 29 public GitHub branches, plus 12 local branches and 13 registered worktrees. History and changed paths were compared for every branch. New full-suite runs covered main, the selected baseline and its prepared combination with the repair; no new full-suite result is claimed for every historical branch. The private remote was not contacted.

| Check | Observed result |
|---|---|
| `main` / `1dfbaff`, full suite | 222 passed, 1 skipped |
| selected baseline / `c18999a`, full suite | 241 passed, 1 skipped |
| 15 citation tests against the original module | 7 failed, 8 passed |
| same 15 tests against the repaired module | 15 passed |
| selected baseline plus repair from `44d84f9`, full suite | **256 passed, 1 skipped in 12.25s** |

New runs used offline Windows/Python 3.11 in the existing environment against isolated exports of exact revisions. Full-suite command: `python -B -m pytest tests -q -p no:cacheprovider --basetemp <isolated-directory>`. The symlink-escape test was skipped because symlink creation was not permitted on this system. No packages were installed. These are regression results, not new real-corpus, generated-answer or Docker-runtime measurements. Docker API access was unavailable here.

The repair retains the best available candidate when combined scores are negative and preserves each actual source document's metadata during fallback context selection. Regressions also cover individual sources, duplicates and context limits. Tests execute the real retrieval module with external model/storage constructors stubbed.

## Unresolved security status

For earlier `c18999a`, [PR CI on December 7](https://github.com/jyenten/local_rag_api/actions/runs/47797401952) passed; its Linux log reports 242 passed, 1 warning. Gitleaks passed. [Python Dependency Audit](https://github.com/jyenten/local_rag_api/actions/runs/47797402015) and [Dependency Review](https://github.com/jyenten/local_rag_api/actions/runs/47797401825) failed on ChromaDB 1.5.9. The audit reported five entries in one package, not necessarily five independent unique defects.

This document is not a new scan of today's advisory database, a remediation claim or a waiver. The new commit's CI must be checked separately. No checks or thresholds are disabled. The PR remains a working integration; production deployment and bypassing checks are outside this step. See [ChromaDB security](CHROMA_SECURITY.md).

## Separate work and next learning step

FAISS/storage `14159ce`, school PostgreSQL work and n8n/LangGraph automation remain separate. Keeping them unmerged does not discard work. The newest automation-line tip in this audit was `bbfd364`, not the old local `73c9046`. Uncommitted files in four original worktrees were preserved; none of the 13 original checkouts was modified, reset or stashed.

The baseline already contained textually identical copies of local `hybrid.py` and its test. Other local retriever changes, manifests and the Windows lock were not imported without review. The old root `LEARNING_LOG.md` is not the newer history's canonical log; use [the current log](LEARNING_LOG.md).

The next main milestone remains [hybrid BM25 + Vector retrieval in the roadmap](ROADMAP.md). RRF helpers and `search_with_ids` exist, but no completed HybridRetriever is registered in the CLI; available modes remain `legacy`, `vector`, `bm25`. Learning should verify score/provenance understanding, then complete the hybrid interface and DEV/RANDOM measurement. TEST remains held out. Existing skill assessments are unchanged.

## Complete pre-integration branch snapshot

Counts mean commits reachable only from selected `c18999a` / only from that branch. This is a historical snapshot before incorporating `44d84f9`, not a live dashboard. `local/` and `GitHub/` identify different refs. Cached `origin/document-search-bm25` and `origin/HEAD` in the old clone were stale, not additional current public branches.

| Reference | Commit | Baseline / branch | Assessment |
|---|---|---:|---|
| `local/agent/bm25-tests` | `646525d` | 69 / 0 | Already contained in selected base |
| `local/agent/phase3-model-hardening` | `8aae380` | 79 / 0 | Already contained in selected base |
| `local/chore/linux-lock-ci` | `a258e85` | 53 / 0 | Already contained in selected base |
| `local/document-search-bm25` | `f9cc7e2` | 62 / 0 | Already contained in selected base |
| `local/experiment/autonomous-dev` | `73c9046` | 24 / 4 | Separate automation lab |
| `local/experiment/vector-backend` | `14159ce` | 53 / 1 | Separate FAISS/storage experiment |
| `local/master` | `3c0bfdd` | 98 / 0 | Already contained in selected base |
| `local/perf/bm25-tokenize-once` | `b7e6a1f` | 23 / 0 | Already contained in selected base |
| `local/retrieval-eval-refactor` | `010d8d1` | 93 / 0 | Already contained in selected base |
| `local/retrieval-eval-refactor¨` | `3c0bfdd` | 98 / 0 | Already contained in selected base |
| `local/review/locked-rag-20261202-142227` | `c18999a` | 0 / 0 | Selected RAG base |
| `local/review/main-sync-20261201-194704` | `2e5386a` | 15 / 0 | Already contained in selected base |
| `GitHub/agent/retrieval-citation-provenance-00000000-0000-4000-8000-000000000075` | `44d84f9` | 16 / 1 | Citation fix incorporated in this PR |
| `GitHub/archive/main-initial-20261028` | `0cb285c` | 144 / 1 | Historical or separate history |
| `GitHub/chore/linux-lock-ci` | `671dcd2` | 7 / 0 | Already contained in selected base |
| `GitHub/dependabot/github_actions/actions/dependency-review-action-5.0.1` | `6bd7733` | 16 / 1 | Separate workflow update |
| `GitHub/dependabot/github_actions/actions/setup-python-7.1.0` | `3d52ed6` | 27 / 0 | Already contained in selected base |
| `GitHub/docs/bilingual-rag-runbooks-20261028` | `9504b1e` | 44 / 0 | Already contained in selected base |
| `GitHub/docs/centralize-markdown-20261028` | `3715529` | 36 / 0 | Already contained in selected base |
| `GitHub/docs/czech-md-navigation-20261028` | `2fe754a` | 38 / 0 | Already contained in selected base |
| `GitHub/docs/dev-loop-owner-policy` | `46ffac2` | 24 / 11 | Separate automation lab |
| `GitHub/docs/local-rag-api-20261029` | `1e58a16` | 31 / 0 | Already contained in selected base |
| `GitHub/docs/portfolio-checkpoint-20261108` | `38d1605` | 21 / 0 | Already contained in selected base |
| `GitHub/docs/portfolio-checkpoint-20261109` | `6dba653` | 17 / 0 | Already contained in selected base |
| `GitHub/docs/portfolio-clarity-20261029` | `bed374d` | 34 / 0 | Already contained in selected base |
| `GitHub/docs/portfolio-current-state-20261029` | `397069b` | 25 / 0 | Already contained in selected base |
| `GitHub/experiment/autonomous-dev` | `b2f4365` | 24 / 14 | Separate automation lab |
| `GitHub/feat/dev-loop-autonomous-prototype` | `bbfd364` | 24 / 16 | Separate automation lab |
| `GitHub/feat/dev-loop-git-publication` | `da25f50` | 24 / 8 | Separate automation lab |
| `GitHub/feat/dev-loop-n8n-control` | `979d4a0` | 24 / 12 | Separate automation lab |
| `GitHub/feat/dev-loop-n8n-publication` | `603f5ea` | 24 / 9 | Separate automation lab |
| `GitHub/feat/dev-loop-n8n-real-jobs` | `100ad40` | 24 / 10 | Separate automation lab |
| `GitHub/feat/dev-loop-stable-service` | `cbd04f9` | 24 / 10 | Separate automation lab |
| `GitHub/main` | `1dfbaff` | 16 / 0 | Already contained in selected base |
| `GitHub/master` | `3c0bfdd` | 98 / 0 | Already contained in selected base |
| `GitHub/perf/bm25-tokenize-once` | `b7e6a1f` | 23 / 0 | Already contained in selected base |
| `GitHub/retrieval-eval-refactor` | `010d8d1` | 93 / 0 | Already contained in selected base |
| `GitHub/review/main-sync-20261201-194704` | `c18999a` | 0 / 0 | Selected RAG base |
| `GitHub/school/postgresql-rag-eight-tables` | `38f5fc7` | 16 / 11 | Separate school database work |
| `GitHub/school/postgresql-rag-seven-tables` | `9052423` | 16 / 8 | Separate school database work |
| `GitHub/security/local-chroma-exposure` | `f58f6f2` | 23 / 0 | Already contained in selected base |

Machine-readable [branch inventory](../audits/2026-12-14/branch-comparison.csv) and [verification](../audits/2026-12-14/verification.json).
