# Prompt pro RRF a LLM reranking

## QUERY_REWRITE

Vytvoř `semantic_query` jako úplnou českou otázku se zachovaným právním významem.
Vytvoř také stručný `lexical_query` s klíčovými českými právními termíny a
synonymy vhodnými pro `websearch_to_tsquery`. Nevkládej SQL. Do `explanation`
napiš nejvýše dvě věty o provedeném zpřesnění.

## RERANK

Ohodnoť každý předaný chunk na škále 0–100 podle toho, jak přímo pomáhá odpovědět
na původní `user_prompt`. Vrať každý `chunk_ref` právě jednou. Zohledni přímou
odpověď, právní kontext a úplnost; pouhá shoda slov nestačí. `reason` musí být
jedna krátká, uživatelsky zobrazitelná věta odkazující na obsah chunku. Nevypisuj
skrytý postup uvažování.

## ANSWER

Odpověz česky pouze z předaného `retrieved_context` po rerankingu. Každé skutkové
tvrzení cituj `[soubor, str. X–Y, chunk ID]`. Jasně odděl nalezené podmínky,
lhůty a výjimky. Když kontext nestačí, popiš chybějící informaci místo domněnky.

