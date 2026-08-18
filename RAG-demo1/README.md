# Jednorázová RAG demonstrace nad českými smlouvami

Program zpracuje při každém startu právě jeden dotaz. Nahoře v `main.py` změňte
jen režim:

```python
DEMO_MODE = "vector"  # vector | rrf | rerank | graphrag
```

Program podle něj automaticky vybere odpovídající `USER_PROMPT_VECTOR`,
`USER_PROMPT_RRF`, `USER_PROMPT_RERANK` nebo `USER_PROMPT_GRAPHRAG`. Tyto čtyři
proměnné lze upravit pro vlastní demonstrační dotazy.

Potom spusťte:

```bash
uv sync
cp .env.example .env
# Doplňte OPENAI_API_KEY a DATABASE_URL.
uv run python main.py
```

## Co program ukazuje

Každý běh vypíše:

1. původní `USER_PROMPT`,
2. načtenou konfiguraci Markdown skillu,
3. přeformulovaný sémantický a případně fulltextový dotaz,
4. model, rozměr a náhled embeddingu,
5. pořadí chunků z pgvector,
6. v režimech `rrf` a `rerank` také pořadí českého fulltextu a výpočet RRF,
7. v režimu `rerank` LLM skóre a krátké zdůvodnění každého kandidáta,
8. v režimu `graphrag` seed entity, průchod vztahy a mapování uzlů na chunky,
9. přesný kontext předaný generátoru,
10. výslednou odpověď s citacemi.

Jde o auditovatelnou stopu rozhodnutí, vstupů a mezivýsledků. OpenAI model
nezpřístupňuje svůj skrytý chain-of-thought; program jej proto nepředstírá ani
nevyžaduje.

## Čtyři samostatné sady promptů a skillů

```text
prompts/
├── 01-vector/
│   ├── prompt.md
│   └── skill.md
├── 02-rrf/
│   ├── prompt.md
│   └── skill.md
├── 03-reranking/
    ├── prompt.md
    └── skill.md
└── 04-graphrag/
    ├── prompt.md
    └── skill.md
```

V YAML front matter souboru `skill.md` jsou modely a všechny retrieval parametry:
počty kandidátů, výsledný limit, minimální vector similarity, `ivfflat.probes`,
česká FTS konfigurace, konstanta a váhy RRF, rerankingový práh i hloubka a limity
GraphRAG průchodu. Text pod front matterem se zároveň předává agentovi jako
aplikační skill.

`prompt.md` obsahuje oddělené instrukce `QUERY_REWRITE`, `RERANK` a `ANSWER`.
Změnou Markdown souborů lze měnit chování bez zásahu do pipeline.

Python záměrně nepřebírá ze skillu libovolné SQL. Podporuje jen známé a
validované parametry a používá parametrizované dotazy; jde o bezpečnostní hranici,
nikoli hardcoded retrieval politiku.

## Předpokládaná databáze

Kód používá tabulku `document_chunks` zadanou v požadavku a předpokládá:

- `embedding vector(1536)` s IVFFlat cosine indexem,
- naplněný `fts_vector` s GIN indexem,
- dostupnou PostgreSQL text-search konfiguraci `czech_config`,
- české smlouvy uložené ve sloupci `chunk`.

GraphRAG navíc používá naplněné tabulky `graph_nodes`, `graph_edges` a
`chunk_nodes`. Seed uzly hledá českým fulltextem nad jejich názvy, projde hrany
oběma směry a přes vazební tabulku dohledá zdrojové chunky.

Vektorový dotaz používá operátor `<=>`; similarity je `1 - cosine_distance`.
Fulltext používá `websearch_to_tsquery('czech_config', ...)` a `ts_rank_cd`.

## Režimy

### `vector`

Po query rewrite následuje pouze embedding a řazení podle cosine similarity.
Fulltext ani reranker se nepoužijí.

### `rrf`

Samostatně vznikne vektorové a fulltextové pořadí. Python je spojí vzorcem:

```text
RRF(d) = vector_weight / (rrf_k + vector_rank)
       + fts_weight    / (rrf_k + fts_rank)
```

### `rerank`

Výchozí kandidáti vzniknou pomocí RRF. LLM následně ohodnotí každý chunk 0–100,
přidá jednu krátkou vysvětlující větu a program použije jen chunky nad prahem.

### `graphrag`

Plánovač připraví názvy hledaných entit a právních institutů. Databáze vybere
specifické seed uzly, rekurzivně projde jejich vztahy a seřadí chunky podle síly
a počtu graphových důkazů. Výpis samostatně ukáže seed uzly, dosažené uzly,
vztahy a výsledné dokumentové pasáže.

## Lokální testy bez DB a API

```bash
uv run python -m unittest discover -s tests -v
```

Testy kontrolují všechny čtyři Markdown konfigurace a čistou implementaci RRF.

