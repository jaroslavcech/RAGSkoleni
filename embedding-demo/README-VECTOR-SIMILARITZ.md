# PorovnÃ¡nÃ­ podobnosti vektorÅ¯

JednoduchÃ½ Python pÅ™Ã­klad pouÅ¾Ã­vajÃ­cÃ­ OpenAI Agents SDK. Agent zavolÃ¡ deterministickÃ½
`compare_vectors` tool, kterÃ½ vypoÄÃ­tÃ¡:

- cosine similarity,
- dot product,
- eukleidovskou L2 distance,
- nÃ¡zornou odvozenou L2 similarity `1 / (1 + distance)`.

L2 je pÅ™irozenÄ› vzdÃ¡lenost: niÅ¾Å¡Ã­ hodnota znamenÃ¡ vÄ›tÅ¡Ã­ podobnost.

## Instalace

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Soubor `.env` uloÅ¾te do stejnÃ©ho adresÃ¡Å™e jako skript:

```dotenv
OPENAI_API_KEY=...
OPENAI_MODEL=gpt-5.6
VECTOR_A=1,2,3
VECTOR_B=2,1,0
```

## SpuÅ¡tÄ›nÃ­ s agentem

```bash
python vector_similarity_agent.py
```

Vektory lze zadat i na pÅ™Ã­kazovÃ© Å™Ã¡dce:

```bash
python vector_similarity_agent.py --vector-a "1,0,1" --vector-b "0.5,0,1"
```

## Kontrola vÃ½poÄtu bez API

```bash
python vector_similarity_agent.py --local-only
```

OpenAI Agents SDK spravuje agentnÃ­ tool loop; matematickÃ½ vÃ½poÄet je zÃ¡mÄ›rnÄ›
v bÄ›Å¾nÃ©m Python toolu, aby nebyl zÃ¡vislÃ½ na numerickÃ© pÅ™esnosti modelu.

Dokumentace: https://developers.openai.com/api/docs/guides/agents/quickstart