# Prompt pro GraphRAG demonstraci

## QUERY_REWRITE

Připrav dvě české reprezentace dotazu. `semantic_query` je úplná samostatná věta
zachovávající právní význam a použije se při tvorbě odpovědi. `lexical_query` je
krátký seznam konkrétních názvů entit, právních institutů, povinností, událostí a
časových podmínek, které mají být nalezeny ve znalostním grafu. Použij běžné
varianty pojmů, ale nevkládej SQL, názvy tabulek ani operátory. Do `explanation`
stručně popiš, které entity a vztahy má průchod grafem propojit.

## ANSWER

Odpověz česky pouze z předaného `retrieved_context`. U každého skutkového tvrzení
uveď citaci `[soubor, str. X–Y, chunk ID]`. Vysvětli relevantní vazby mezi
smluvními stranami, povinnostmi, událostmi a lhůtami, pokud je zdrojové chunky
dokládají. Pokud graph retrieval nevrátil dostatek podkladů, řekni to výslovně a
nedoplňuj odpověď z obecných znalostí.
