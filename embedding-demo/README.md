# Názorná demonstrace OpenAI embeddingů

Malý výukový projekt pro školení RAG. Ukazuje:

1. převod textu na embedding a několik prvních souřadnic vektoru,
2. ruční výpočet kosinové podobnosti dvou vektorů,
3. srovnání stejného významu v češtině, angličtině a němčině,
4. použití stejných funkcí jako nástrojů agenta v OpenAI Agents SDK.

Program posílá všechny texty v příkazu `demo` jedním dávkovým voláním Embeddings
API. Nezobrazuje celý 1536rozměrný vektor; pouze jeho délku, normu a prvních deset
hodnot.

## Instalace

Požadavky: Python 3.11+ a doporučeně `uv`.

```bash
cp .env.example .env
# Do .env doplňte vlastní OPENAI_API_KEY.
uv sync
```

Alternativa bez `uv`:

```bash
python -m venv .venv
source .venv/bin/activate       # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e .
```

## 1. Pevně definovaná názorná ukázka

```bash
uv run python main.py demo
```

Vlastní dvojice vět:

```bash
uv run python main.py demo \
  --text-a "Jak obnovím heslo?" \
  --text-b "Postup pro nastavení nového hesla."
```

Výstup obsahuje ukázku vektoru, mezivýsledky vzorce

```text
cos(a,b) = (a · b) / (||a|| × ||b||)
```

a barevnou matici podobností. Čím vyšší hodnota, tím podobnější význam model
obvykle zachytil. Hodnota ale není pravděpodobnost ani univerzální rozhodovací
práh; práh se musí kalibrovat na datech konkrétní aplikace.

## 2. Varianta řízená agentem

```bash
uv run python main.py agent
```

Nebo položte vlastní otázku:

```bash
uv run python main.py agent \
  "Porovnej věty 'Kočka spí na pohovce' a 'A cat is sleeping on the sofa' a vysvětli výsledek."
```

Agent používá dekorátor `@function_tool`, volá deterministické funkce pro
embedding a cosine similarity a teprve potom výsledek česky interpretuje.
Příkaz `agent` proto spotřebuje kromě embeddingů také jedno či více volání
generativního modelu nastaveného přes `AGENT_MODEL`.

## Konfigurace v `.env`

| Proměnná | Výchozí hodnota | Význam |
|---|---|---|
| `OPENAI_API_KEY` | povinná | API klíč; `.env` je ignorován Gitem |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | embeddingový model |
| `EMBEDDING_DIMENSIONS` | prázdná | volitelné zkrácení vektoru přes API |
| `AGENT_MODEL` | `gpt-5.6` | model výukového agenta |

## Lokální test bez API volání

```bash
uv run python -m unittest discover -s tests -v
```

Test kontroluje lokální implementaci kosinové podobnosti; API klíč nepotřebuje.
