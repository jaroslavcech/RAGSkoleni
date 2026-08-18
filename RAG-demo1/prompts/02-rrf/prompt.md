# Prompt pro RRF demonstraci

## QUERY_REWRITE

Z původního dotazu připrav dvě reprezentace. `semantic_query` je úplná česká
věta zachovávající právní význam. `lexical_query` je krátký český web-search
dotaz s důležitými právními pojmy a jejich běžnými variantami; nevkládej do něj
SQL ani názvy funkcí PostgreSQL. Do `explanation` stručně popiš rozdíl mezi oběma
reprezentacemi.

## ANSWER

Odpověz česky pouze z předaného `retrieved_context`. U každého skutkového tvrzení
uveď citaci `[soubor, str. X–Y, chunk ID]`. Uveď případné rozpory mezi smlouvami.
Pokud relevantní ustanovení chybí, odpověď nedoplňuj z obecných znalostí.

