# Hybridní retrieval — měření DEV/RANDOM 14. 12. 2026

[English](../en/HYBRID_EVALUATION_2026_12_14.md) · [Implementace s ukázkami kódu](HYBRID_RETRIEVAL.md)

## Výsledek a rozhodnutí

Dokončeno měření podle [stávající kotvy roadmapy](ROADMAP.md#cz-aktuální-zaměření-vývoje). Hybrid s RRF je funkční kompromis, ne univerzálně lepší retriever. Na DEV má nejlepší MRR Vector, na RANDOM BM25. Hybrid u obou sad dorovnal nejlepší Hit@8, ale je pomalejší. Zůstává samostatnou volbou offline evaluace; měření samo neopravňuje změnit výchozí HTTP pipeline ani přijmout bezpečnostní výjimku.

| Dataset | Retriever | MRR | Hit@1 | Hit@3 | Hit@5 | Hit@8 | Mean ms | P50 ms | P95 ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DEV | bm25 | 0.7171 | 60% | 80% | 85% | 90% | 8.82 | 8.66 | 12.34 |
| DEV | vector | 0.8321 | 75% | 90% | 90% | 95% | 13.22 | 12.98 | 16.41 |
| DEV | hybrid | 0.7875 | 70% | 90% | 95% | 95% | 24.93 | 23.15 | 32.57 |
| RANDOM | bm25 | 0.8133 | 72% | 92% | 92% | 92% | 10.68 | 10.02 | 17.36 |
| RANDOM | vector | 0.6050 | 44% | 72% | 80% | 84% | 13.46 | 13.29 | 16.21 |
| RANDOM | hybrid | 0.7780 | 68% | 84% | 92% | 92% | 26.44 | 25.93 | 31.94 |

MRR hodnotí pořadí prvního správného důkazu: 1 je první místo, 1/2 druhé atd.; nenalezený důkaz přispívá nulou. Hit@8 znamená přítomnost správného důkazu mezi osmi výsledky. Hybrid má na DEV 19/20 a na RANDOM 23/25 takových zásahů. Jde o kvalitu retrievalu, nikoli generované odpovědi.

Proti BM25 hybrid zlepšil reciprocal rank u 5 DEV otázek a zhoršil u 1; na RANDOM zlepšil 2 a zhoršil 4. Proti Vector zlepšil 2 DEV a zhoršil 3; na RANDOM zlepšil 11 a nezhoršil žádnou. Ostatní případy se shodují. RRF tedy může pomoci slabšímu vyhledávači a současně posunout správný výsledek silnějšího níže.

Další vyhodnocení má vycházet z konkrétních selhání DEV. RANDOM zde slouží kontrole robustnosti; nevybíráme podle něj nové váhy ani parametry. TEST nebyl vyhodnocen. Během tohoto měření se neměnil kód řazení, k=60, limit 8, golden evidence ani původní historie.

## Protokol

- Retrieval implementace: `eb1974f9696d59537d9654cadcb6de2edc0c668c`; měřicí skript je zveřejněn zvlášť jako `scripts/benchmark_retrieval.py` a má v souhrnu vlastní SHA-256. Byl přidán až k měření, proto raw EvaluationRun uvádí `git_dirty=true`; to není tvrzení, že byly změněny původní worktrees.
- Jediná kolekce `ospf`: 2 426 chunků z aktuálních tří PDF (618/1 423/385). Archivní PDF není součástí tohoto indexu. Před kopírováním a po něm souhlasily hashe všech 11 souborů indexu; po měření zůstaly původní soubory také stejné. Dotazy pracovaly jen s izolovanou kopií.
- DEV obsahuje 20 a RANDOM 25 otázek. Jejich SHA-256 jsou v [souhrnu](../experiments/2026-12-14-hybrid/summary.json), stejně jako hashe tří PDF, otisk indexu, konfigurace a verze balíčků. Původní přesné parametry ingestu nejsou nezávisle zaznamenány; pevný snapshot umožňuje tuto kontrolovanou komparaci, nikoli automaticky bitově shodný rebuild.
- `all-MiniLM-L6-v2`, lokální revize `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`, 384 rozměrů, CPU, normalize_embeddings=False. CPU odpovídá výchozí konfiguraci Chroma wrapperu v projektu; nejde o GPU benchmark. Na pěti uložených textech maximální absolutní rozdíl nových a uložených vektorů byl přibližně 8,29e-8, nejnižší kosinová podobnost 0,99999996.
- Model byl načten přímo z již uloženého lokálního snapshotu a zaregistrován pod původním Chroma aliasem. Tím se obešla síťová inicializace, která při prvním pokusu selhala na chybějícím socksio v proxy prostředí. Nic se nestahovalo ani neinstalovalo a inferenční konfigurace zůstala stejná.
- Každý retriever nejprve prošel všemi 45 otázkami jako warmup. Následovaly tři celé průchody s rotací pořadí strategií. První pozice shodné evidence i metriky kvality byly mezi opakováními stejné; úplné pořadí všech ID nebylo ukládáno.
- Latence zahrnuje pouze `search()`: CPU embedding dotazu, práci databáze a případnou BM25/RRF část. Nezahrnuje načtení modelu, inicializaci BM25, warmup ani HTTP/generování odpovědi. Tabulka sdružuje 60 měřených volání na DEV a 75 na RANDOM pro každý retriever; mean je aritmetický průměr, P50 medián a P95 nearest-rank percentil.
- Tři opakování nejsou tři nezávislé sady otázek. Malý korpus a 20/25 otázek neprokazují obecnou převahu ani statistickou významnost; latence může záviset na jiných běžících aplikacích.

## Reprodukce a vysvětlení kódu

Připrav stabilní kopii indexu a existující lokální snapshot stejného modelu. Nastav `$IndexSnapshot`, `$EmbeddingSnapshot` a nový `$NewOutputDir`; výstupní adresář nesmí existovat. Ze složky `rag_api_project/`:

```powershell
python -m scripts.benchmark_retrieval `
    --index-dir $IndexSnapshot `
    --embedding-snapshot $EmbeddingSnapshot `
    --output-dir $NewOutputDir `
    --source-commit eb1974f9696d59537d9654cadcb6de2edc0c668c `
    --repeats 3
```

`--source-commit` identifikuje retrieval implementaci tohoto experimentu; měřicí driver je identifikován vlastním SHA-256. Skript drží nastavení a snapshot stejné, načte pouze DEV/RANDOM a opakovaně použije stávající `evaluate_dataset` a `TimedRetriever`. Každý raw běh uchová ID otázek, první evidence rank, reciprocal rank, agregáty a latence. Existující historii CLI nepřepisuje a odmítne přepsat již existující výstupní adresář.

[Souhrn a provenance](../experiments/2026-12-14-hybrid/summary.json) · [CSV](../experiments/2026-12-14-hybrid/comparison.csv) · [18 úplných běhů JSONL](../experiments/2026-12-14-hybrid/runs.jsonl). Artefakty neobsahují text chunků, PDF ani váhy modelů. Původní baseline zůstaly zachované.

## Konkrétní DEV případy k dalšímu rozboru

| ID otázky | BM25 první správná evidence | Vector | Hybrid |
|---|---:|---:|---:|
| ospf_dev_001 | 2 | 2 | 3 |
| routing_dev_001 | 7 | 1 | 3 |
| nat_dev_001 | nenalezena v top 8 | 1 | 3 |

Zhoršené pozice jsou naměřené. Příčina na úrovni jednotlivých chunků vyžaduje další rozbor DEV; samotná shoda obou vyhledávačů není důkaz věcné správnosti. Testy celého projektu po doplnění driveru a čtyř jeho CLI guardů: **291 passed, 1 skipped in 13.22s**.
