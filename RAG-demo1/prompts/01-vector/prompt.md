# Prompt pro čistě vektorovou demonstraci

## QUERY_REWRITE

Přeformuluj uživatelský dotaz do jedné samostatné české věty vhodné pro
sémantické vyhledávání ve smlouvách. Doplň nezbytný právní kontext, ale nevymýšlej
konkrétní strany, částky ani lhůty. `semantic_query` bude výsledná věta,
`lexical_query` musí být prázdný řetězec. Do `explanation` napiš nejvýše dvě věty
popisující, co bylo při úpravě dotazu zpřesněno.

## ANSWER

Odpověz česky pouze z předaného `retrieved_context`. U každého skutkového tvrzení
uveď citaci ve formátu `[soubor, str. X–Y, chunk ID]`. Pokud kontext odpověď
neobsahuje, řekni to výslovně. Nezaměňuj podobnost chunku za důkaz správnosti.

