from __future__ import annotations

import json
from collections.abc import Sequence

from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table

from rag_demo.models import Chunk, GraphEdge, GraphNode, QueryPlan, SkillConfig


class TracePrinter:
    def __init__(self) -> None:
        self.console = Console()
        self.phase_number = 0

    def phase(self, title: str) -> None:
        self.phase_number += 1
        self.console.rule(f"[bold cyan]{self.phase_number}. {title}")

    def input(self, mode: str, prompt: str) -> None:
        self.phase("Vstup programu")
        self.console.print(f"[bold]Režim:[/bold] {mode}")
        self.console.print(Panel(prompt, title="USER_PROMPT", border_style="cyan"))
        self.console.print(
            "[dim]Zobrazujeme auditovatelná rozhodnutí a mezivýsledky, "
            "nikoli skrytý chain-of-thought modelu.[/dim]"
        )

    def config(self, config: SkillConfig, directory: str) -> None:
        self.phase("Načtení promptu a skillu")
        self.console.print(f"[bold]Adresář:[/bold] {directory}")
        data = config.model_dump(exclude_none=True)
        self.console.print(Syntax(json.dumps(data, ensure_ascii=False, indent=2), "json"))

    def query_plan(self, original: str, plan: QueryPlan) -> None:
        self.phase("Úprava vstupního dotazu")
        table = Table(show_header=False, box=None)
        table.add_column(style="bold", width=24)
        table.add_column()
        table.add_row("Původní dotaz", original)
        table.add_row("Sémantický dotaz", plan.semantic_query)
        table.add_row("Fulltextový dotaz", plan.lexical_query or "— nepoužívá se —")
        table.add_row("Stručné zdůvodnění", plan.explanation)
        self.console.print(table)

    def embedding(self, model: str, vector: Sequence[float]) -> None:
        self.phase("Vytvoření embeddingu dotazu")
        preview = ", ".join(f"{value:+.5f}" for value in vector[:10])
        self.console.print(f"[bold]Model:[/bold] {model}")
        self.console.print(f"[bold]Rozměr:[/bold] {len(vector)}")
        self.console.print(f"[bold]Prvních 10 hodnot:[/bold] {preview}")

    def chunks(self, title: str, chunks: Sequence[Chunk]) -> None:
        self.phase(title)
        show_graph = any(chunk.graph_score is not None for chunk in chunks)
        table = Table(show_lines=True)
        table.add_column("#", justify="right")
        table.add_column("chunk_ref")
        table.add_column("soubor")
        table.add_column("str.")
        table.add_column("vector", justify="right")
        table.add_column("fts", justify="right")
        table.add_column("RRF", justify="right")
        if show_graph:
            table.add_column("graph", justify="right")
            table.add_column("graph důkazy")
        table.add_column("náhled")
        for index, chunk in enumerate(chunks, 1):
            pages = _pages(chunk)
            preview = " ".join(chunk.text.split())[:100]
            values = [
                str(index),
                chunk.chunk_ref,
                chunk.file_name,
                pages,
                _number(chunk.vector_score),
                _number(chunk.fts_score),
                _number(chunk.rrf_score, 6),
            ]
            if show_graph:
                values.extend(
                    [
                        _number(chunk.graph_score, 6),
                        "\n".join(chunk.graph_evidence) or "—",
                    ]
                )
            values.append(preview)
            table.add_row(*values)
        self.console.print(table)

    def graph_nodes(self, title: str, nodes: Sequence[GraphNode]) -> None:
        self.phase(title)
        table = Table(show_lines=True)
        table.add_column("#", justify="right")
        table.add_column("typ")
        table.add_column("uzel")
        table.add_column("hloubka", justify="right")
        table.add_column("skóre", justify="right")
        for index, node in enumerate(nodes, 1):
            table.add_row(
                str(index),
                node.node_type,
                node.name,
                str(node.depth),
                _number(node.score, 6),
            )
        self.console.print(table)

    def graph_edges(self, edges: Sequence[GraphEdge], limit: int) -> None:
        self.phase("Vztahy mezi dosaženými uzly")
        table = Table(show_lines=True)
        table.add_column("zdroj")
        table.add_column("vztah")
        table.add_column("cíl")
        for edge in edges:
            table.add_row(edge.from_node, edge.relation_type, edge.to_node)
        self.console.print(table)
        if len(edges) == limit:
            self.console.print(
                f"[dim]Výpis je omezen konfigurací na {limit} vztahů.[/dim]"
            )

    def reranking(self, chunks: Sequence[Chunk]) -> None:
        self.phase("LLM reranking kandidátů")
        table = Table(show_lines=True)
        table.add_column("#", justify="right")
        table.add_column("chunk_ref")
        table.add_column("skóre", justify="right")
        table.add_column("stručné zdůvodnění modelu")
        for index, chunk in enumerate(chunks, 1):
            table.add_row(
                str(index),
                chunk.chunk_ref,
                str(chunk.rerank_score),
                chunk.rerank_reason or "",
            )
        self.console.print(table)

    def context(self, chunks: Sequence[Chunk]) -> None:
        self.phase("Sestavení kontextu pro odpověď")
        for index, chunk in enumerate(chunks, 1):
            title = f"{index}. {chunk.file_name}, str. {_pages(chunk)}, chunk {chunk.chunk_ref}"
            self.console.print(Panel(chunk.text, title=title, border_style="blue"))

    def answer(self, answer: str) -> None:
        self.phase("Výsledná RAG odpověď")
        self.console.print(Panel(answer, border_style="green"))

    def error(self, message: str) -> None:
        self.console.print(f"[bold red]Chyba:[/bold red] {message}")


def _pages(chunk: Chunk) -> str:
    if chunk.page_start is None:
        return "?"
    if chunk.page_end is None or chunk.page_end == chunk.page_start:
        return str(chunk.page_start)
    return f"{chunk.page_start}–{chunk.page_end}"


def _number(value: float | None, precision: int = 4) -> str:
    return "—" if value is None else f"{value:.{precision}f}"

