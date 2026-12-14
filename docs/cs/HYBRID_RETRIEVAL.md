# Hybridní retrieval: BM25 + Vector + RRF

[English](../en/HYBRID_RETRIEVAL.md) · [Dokumentace](../README.md)

Tato implementace dokončuje vyhledávací a CLI část milníku určeného [kotvou roadmapy](ROADMAP.md#cz-aktuální-zaměření-vývoje). Následuje měření DEV/RANDOM proti zachovaným baseline. Původní cíl, pořadí a kritéria roadmapy zůstávají platná.

## Jak funguje kód

`app/retrievers/hybrid.py` obsahuje `HybridRetriever`. Vytvoří stávající BM25 a Vector retriever se stejnou konfigurací kolekce. Oba vrátí seřazené výsledky přes `search_with_ids()`. Chunky se spojují podle ID; dvě různé stránky se shodným textem se nesmějí slít jen podle textu.

RRF používá pořadí od jedničky a příspěvek `1 / (60 + rank)`. Každé pořadí přidá vlastní příspěvek:

```python
scores = {}
for ranking in (bm25_docs, vector_docs):
    for rank, doc_id in enumerate(ranking, start=1):
        scores[doc_id] = scores.get(doc_id, 0.0) + rrf_contribution(rank)
```

`scores.get(doc_id, 0.0)` vrátí dosavadní skóre, případně nulu. Přičtení zachová příspěvek prvního vyhledávače. Pouhé `scores[doc_id] = contribution` by ho při druhém výskytu přepsalo. Surové BM25 skóre a Chroma vzdálenost se zde nesčítají: mají jiný význam i měřítko.

```python
from app.retrievers.hybrid import fuse_rankings

assert fuse_rankings(["A", "B"], ["B", "C"]) == ["B", "A", "C"]
```

B získá `1/62 + 1/61`, A `1/61`, C `1/62`. Vyšší součet znamená lepší pořadí. Při shodě rozhodne vzestupné ID. Každý zdroj používá stávající limit `retrieval_results`; po sloučení se znovu vybere nejvýše tento počet výsledků. Parametr RRF zůstává 60.

## Rozhraní a zachování zdrojů

- `search_with_ids(question)` vrací čtyři zarovnané seznamy: ID, texty, RRF skóre, metadata.
- `search(question)` zachovává společné rozhraní se třemi seznamy: texty, RRF skóre, metadata. Druhý seznam obsahuje skóre s významem „vyšší je lepší“, nikoli vzdálenosti.
- Metadata se kopírují. Opakované dotazy nezačínají se skóre předchozího dotazu.
- Nesouhlasící délky, prázdná/neplatná či opakovaná ID uvnitř jednoho zdroje a konfliktní text/metadata stejného ID vyvolají chybu. Společné ID mezi oběma zdroji je očekávané a dostane dva příspěvky.
- Během měření neměň index: BM25 načítá korpus při inicializaci, zatímco Vector dotazuje kolekci. Kontrola konfliktů nenahrazuje neměnný snapshot indexu.

## Evaluační CLI

Ze složky `rag_api_project/` ve větvi obsahující tuto změnu:

```powershell
python -m scripts.evaluate_retrieval --retriever hybrid --dataset dev
python -m scripts.evaluate_retrieval --retriever hybrid --dataset random
```

Příkazy zapisují `eval/results/dev_hybrid_runs.jsonl` a `eval/results/random_hybrid_runs.jsonl`, maximálně 10 běhů na soubor. Původní historie BM25/Vector se nepřepisují. Platí stávající záznam Git provenance, dataset hash, konfigurace, MRR/Hit@K a latence. Podmínky srovnání určuje [evaluační metodika](EVALUATION.md). TEST zůstává mimo volby tohoto CLI. HTTP `/ask` se touto změnou nepřepojuje na hybrid.

## Co je skutečně ověřeno

- Cílené testy RRF, hybridního retrieveru a CLI: **60 passed in 1.35s**.
- Celá projektová sada: **287 passed, 1 skipped in 12.52s**, offline Windows/Python 3.11 bez instalace balíčků. Skip je nepovolené vytváření symlinků.
- Regrese ověřují pořadí nezávislé na velikosti původních skóre, souběh ID, prázdné zdroje, limit, zachování metadat, chybné payloady a chyby backendů. Integrační případ propojuje skutečné třídy BM25, Vector a Hybrid s falešnou kolekcí a evaluačním runnerem, bez inicializace modelu.
- Celý CLI postup ukládání historie a latence je otestován také pro `hybrid` na obou datasetech se syntetickými fixtures.

**Skutečné DEV/RANDOM měření korpusu se v tomto kroku nespouštělo.** Není tedy doloženo, že hybrid zlepšil MRR nebo latenci. Příkazy výše jsou připravené pro další krok; neprovádí se nový ingest ani změna gold evidence. Bezpečnostní nálezy ChromaDB/orjson a schvalování integrace do main zůstávají samostatně zaznamenané v PR #23.


## Navazující skutečné měření — 14. 12. 2026

Implementační krok výše byl následován [dokončeným DEV/RANDOM měřením](HYBRID_EVALUATION_2026_12_14.md): Vector má nejlepší DEV MRR, BM25 nejlepší RANDOM MRR a Hybrid dorovnává nejlepší Hit@8 na obou sadách. Podrobnosti, omezení a reprodukční skript jsou v reportu.
