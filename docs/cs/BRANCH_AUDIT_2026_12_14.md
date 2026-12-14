# Audit větví a základ pokračování — 14. 12. 2026

[English](../en/BRANCH_AUDIT_2026_12_14.md) · [Dokumentace](../README.md)

## Výsledek

Pro pokračování RAG byl vybrán `c18999a` z `review/main-sync-20261201-194704`, protože obsahuje tehdejší GitHub `main` (`1dfbaff`) a dalších 16 commitů: rozhraní retrieverů s ID, RRF funkce a testy, Linux lock a návazné build/CI změny. Existující lokální větev `review/locked-rag-20261202-142227` ukazovala na stejný commit a měla čistý pracovní strom. Lokální větev `review/main-sync-20261201-194704` byla naproti tomu stále na starším `2e5386a`; stejné jméno lokální a vzdálené větve nezaručuje stejný stav.

Na výslovný pokyn vlastníka se výsledky zveřejňují přímo v GitHubu. [PR #23](https://github.com/jyenten/local_rag_api/pull/23) nově zahrnuje také ověřenou opravu citací z [PR #21](https://github.com/jyenten/local_rag_api/pull/21), commit `44d84f9`. Její převzetí nezahrnuje nové schopnosti hybridního retrieveru ani změnu architektury. Tento záznam není tvrzením, že PR už byl sloučen do `main`.

## Rozsah a výsledky

Živě ověřeno 29 veřejných GitHub větví, dále 12 lokálních větví a 13 registrovaných worktrees. Byla porovnána historie a změněné cesty všech větví; nová plná sada testů běžela u main, vybraného základu a jejich nyní připravené kombinace s opravou. Neprovádělo se nové úplné testování každé historické větve. Soukromý remote nebyl kontaktován.

| Kontrola | Skutečný výsledek |
|---|---|
| `main` / `1dfbaff`, plná sada | 222 passed, 1 skipped |
| vybraný základ / `c18999a`, plná sada | 241 passed, 1 skipped |
| 15 testů citací proti původnímu modulu | 7 failed, 8 passed |
| stejných 15 testů proti opravenému modulu | 15 passed |
| vybraný základ + oprava z `44d84f9`, plná sada | **256 passed, 1 skipped in 12.25s** |

Nové běhy proběhly offline na Windows v existujícím Python 3.11 prostředí, nad oddělenými exporty přesných revizí. Příkaz plné sady: `python -B -m pytest tests -q -p no:cacheprovider --basetemp <isolated-directory>`. Přeskočen je test symlinkového úniku: tento systém nedovolil vytvořit symlink. Balíčky se neinstalovaly. Jde o regresní testy, nikoli novou evaluaci korpusu, odpovědí nebo Docker runtime. Docker API zde nebylo přístupné.

Oprava ponechává nejlepší dostupný kandidát i při záporném kombinovaném skóre a při záložním výběru kontextu zachovává metadata skutečného zdrojového dokumentu. Regrese ověřují také jednotlivé zdroje, duplicity a limit kontextu. Testy používají skutečný retrieval modul s náhradami konstruktorů externích modelů a databáze.

## Otevřený bezpečnostní stav

U dřívějšího `c18999a` prošlo [PR CI z 7. 12.](https://github.com/jyenten/local_rag_api/actions/runs/47797401952), jeho Linux log uvádí 242 passed, 1 warning. Gitleaks prošel. [Python Dependency Audit](https://github.com/jyenten/local_rag_api/actions/runs/47797402015) a [Dependency Review](https://github.com/jyenten/local_rag_api/actions/runs/47797401825) selhaly na ChromaDB 1.5.9. Audit hlásil 5 záznamů ve stejném balíčku, nikoli nutně 5 nezávislých unikátních chyb.

Tento záznam nepředstavuje nový dnešní scan databáze zranitelností, vyřešení nálezů ani výjimku. Výsledky CI nového commitu musí být ověřeny zvlášť. Kontroly ani jejich prahy se nevypínají. PR zůstává pracovní integrací; produkční nasazení ani obejití kontrol není součástí tohoto kroku. Viz [bezpečnost ChromaDB](CHROMA_SECURITY.md).

## Oddělená práce a další výuka

FAISS/storage `14159ce`, školní PostgreSQL a n8n/LangGraph automatizace zůstávají samostatné. Jejich nesloučení není ztráta práce. Nejnovější konec automatizační linie v tomto auditu byl `bbfd364`; místní starý `73c9046` nepopisuje její celý vývoj. Rozpracované soubory ve čtyřech původních worktrees zůstaly zachované; ani jeden z 13 původních checkoutů nebyl změněn, resetován či stashován.

Základ již obsahoval textově shodné lokální `hybrid.py` a jeho test. Jiné lokální změny retrieverů, manifestů a Windows lock nebyly bez revize automaticky převzaty. Starý root `LEARNING_LOG.md` není aktuální deník nové historie; použij [kanonický deník](LEARNING_LOG.md).

Hlavní další milník zůstává [hybridní BM25 + Vector retrieval podle roadmapy](ROADMAP.md#cz-aktuální-zaměření-vývoje). RRF helpery a `search_with_ids` existují, ale hotový HybridRetriever není registrovaný v CLI; dostupné režimy jsou stále `legacy`, `vector`, `bm25`. Další výuka má ověřit pochopení skóre a provenance, následně dokončit rozhraní hybridu a měření DEV/RANDOM. TEST zůstává vyhrazený. Dosavadní hodnocení dovedností se nemění.

## Úplný snímek větví před integrací

Čísla jsou počty commitů pouze ve vybraném základu `c18999a` / pouze v dané větvi. Tabulka je historický snímek před začleněním `44d84f9`, nikoli automaticky aktualizovaný stav. `local/` a `GitHub/` označují různé reference. Uložené `origin/document-search-bm25` a `origin/HEAD` v původním klonu byly zastaralé; nejde o další současnou veřejnou větev.

| Reference | Commit | Základ / větev | Posouzení |
|---|---|---:|---|
| `local/agent/bm25-tests` | `646525d` | 69 / 0 | Již obsaženo ve zvoleném základu |
| `local/agent/phase3-model-hardening` | `8aae380` | 79 / 0 | Již obsaženo ve zvoleném základu |
| `local/chore/linux-lock-ci` | `a258e85` | 53 / 0 | Již obsaženo ve zvoleném základu |
| `local/document-search-bm25` | `f9cc7e2` | 62 / 0 | Již obsaženo ve zvoleném základu |
| `local/experiment/autonomous-dev` | `73c9046` | 24 / 4 | Samostatná automatizační laboratoř |
| `local/experiment/vector-backend` | `14159ce` | 53 / 1 | Samostatný FAISS/storage experiment |
| `local/master` | `3c0bfdd` | 98 / 0 | Již obsaženo ve zvoleném základu |
| `local/perf/bm25-tokenize-once` | `b7e6a1f` | 23 / 0 | Již obsaženo ve zvoleném základu |
| `local/retrieval-eval-refactor` | `010d8d1` | 93 / 0 | Již obsaženo ve zvoleném základu |
| `local/retrieval-eval-refactor¨` | `3c0bfdd` | 98 / 0 | Již obsaženo ve zvoleném základu |
| `local/review/locked-rag-20261202-142227` | `c18999a` | 0 / 0 | Zvolený RAG základ |
| `local/review/main-sync-20261201-194704` | `2e5386a` | 15 / 0 | Již obsaženo ve zvoleném základu |
| `GitHub/agent/retrieval-citation-provenance-00000000-0000-4000-8000-000000000075` | `44d84f9` | 16 / 1 | Oprava citací začleněná v tomto PR |
| `GitHub/archive/main-initial-20261028` | `0cb285c` | 144 / 1 | Historická nebo oddělená historie |
| `GitHub/chore/linux-lock-ci` | `671dcd2` | 7 / 0 | Již obsaženo ve zvoleném základu |
| `GitHub/dependabot/github_actions/actions/dependency-review-action-5.0.1` | `6bd7733` | 16 / 1 | Samostatná aktualizace workflow |
| `GitHub/dependabot/github_actions/actions/setup-python-7.1.0` | `3d52ed6` | 27 / 0 | Již obsaženo ve zvoleném základu |
| `GitHub/docs/bilingual-rag-runbooks-20261028` | `9504b1e` | 44 / 0 | Již obsaženo ve zvoleném základu |
| `GitHub/docs/centralize-markdown-20261028` | `3715529` | 36 / 0 | Již obsaženo ve zvoleném základu |
| `GitHub/docs/czech-md-navigation-20261028` | `2fe754a` | 38 / 0 | Již obsaženo ve zvoleném základu |
| `GitHub/docs/dev-loop-owner-policy` | `46ffac2` | 24 / 11 | Samostatná automatizační laboratoř |
| `GitHub/docs/local-rag-api-20261029` | `1e58a16` | 31 / 0 | Již obsaženo ve zvoleném základu |
| `GitHub/docs/portfolio-checkpoint-20261108` | `38d1605` | 21 / 0 | Již obsaženo ve zvoleném základu |
| `GitHub/docs/portfolio-checkpoint-20261109` | `6dba653` | 17 / 0 | Již obsaženo ve zvoleném základu |
| `GitHub/docs/portfolio-clarity-20261029` | `bed374d` | 34 / 0 | Již obsaženo ve zvoleném základu |
| `GitHub/docs/portfolio-current-state-20261029` | `397069b` | 25 / 0 | Již obsaženo ve zvoleném základu |
| `GitHub/experiment/autonomous-dev` | `b2f4365` | 24 / 14 | Samostatná automatizační laboratoř |
| `GitHub/feat/dev-loop-autonomous-prototype` | `bbfd364` | 24 / 16 | Samostatná automatizační laboratoř |
| `GitHub/feat/dev-loop-git-publication` | `da25f50` | 24 / 8 | Samostatná automatizační laboratoř |
| `GitHub/feat/dev-loop-n8n-control` | `979d4a0` | 24 / 12 | Samostatná automatizační laboratoř |
| `GitHub/feat/dev-loop-n8n-publication` | `603f5ea` | 24 / 9 | Samostatná automatizační laboratoř |
| `GitHub/feat/dev-loop-n8n-real-jobs` | `100ad40` | 24 / 10 | Samostatná automatizační laboratoř |
| `GitHub/feat/dev-loop-stable-service` | `cbd04f9` | 24 / 10 | Samostatná automatizační laboratoř |
| `GitHub/main` | `1dfbaff` | 16 / 0 | Již obsaženo ve zvoleném základu |
| `GitHub/master` | `3c0bfdd` | 98 / 0 | Již obsaženo ve zvoleném základu |
| `GitHub/perf/bm25-tokenize-once` | `b7e6a1f` | 23 / 0 | Již obsaženo ve zvoleném základu |
| `GitHub/retrieval-eval-refactor` | `010d8d1` | 93 / 0 | Již obsaženo ve zvoleném základu |
| `GitHub/review/main-sync-20261201-194704` | `c18999a` | 0 / 0 | Zvolený RAG základ |
| `GitHub/school/postgresql-rag-eight-tables` | `38f5fc7` | 16 / 11 | Samostatná školní databázová práce |
| `GitHub/school/postgresql-rag-seven-tables` | `9052423` | 16 / 8 | Samostatná školní databázová práce |
| `GitHub/security/local-chroma-exposure` | `f58f6f2` | 23 / 0 | Již obsaženo ve zvoleném základu |

Strojově čitelný [soupis větví](../audits/2026-12-14/branch-comparison.csv) a [ověření](../audits/2026-12-14/verification.json).
