"""Terminalova prezentace vysledku pomoci Rich."""

from __future__ import annotations

from collections.abc import Sequence

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from demo_data import LanguageSample
from embedding_service import SimilarityCalculation, vector_norm


console = Console()


def show_embedding(
    text: str, vector: Sequence[float], model: str, preview_size: int = 10
) -> None:
    preview = ", ".join(f"{value:+.5f}" for value in vector[:preview_size])
    console.print(
        Panel.fit(
            f"[bold]Text:[/bold] {text}\n"
            f"[bold]Model:[/bold] {model}\n"
            f"[bold]Pocet rozmeru:[/bold] {len(vector)}\n"
            f"[bold]L2 norma:[/bold] {vector_norm(vector):.6f}\n"
            f"[bold]Prvnich {preview_size} souradnic:[/bold]\n{preview}",
            title="1. Text -> embedding",
            border_style="cyan",
        )
    )


def show_pair_similarity(
    text_a: str, text_b: str, calculation: SimilarityCalculation
) -> None:
    table = Table(title="2. Kosinova podobnost dvou embeddingu")
    table.add_column("Velicina", style="bold")
    table.add_column("Hodnota", justify="right")
    table.add_row("Skalarni soucin a . b", f"{calculation.dot_product:.6f}")
    table.add_row("Norma ||a||", f"{calculation.norm_a:.6f}")
    table.add_row("Norma ||b||", f"{calculation.norm_b:.6f}")
    table.add_row(
        "cos(a,b)", f"[bold green]{calculation.cosine_similarity:.6f}[/bold green]"
    )
    console.print(f"\n[bold]A:[/bold] {text_a}")
    console.print(f"[bold]B:[/bold] {text_b}")
    console.print(table)
    console.print(
        "[dim]Vzorec: cos(a,b) = (a . b) / (||a|| x ||b||). "
        "Vyssi hodnota obvykle znamena podobnejsi vyznam.[/dim]"
    )


def show_language_matrix(
    samples: Sequence[LanguageSample], matrix: Sequence[Sequence[float]]
) -> None:
    table = Table(title="3. Srovnani vyznamu napric jazyky", show_lines=True)
    table.add_column("Text", style="bold")
    for sample in samples:
        table.add_column(sample.code, justify="center")

    for row_sample, row in zip(samples, matrix):
        cells = [_score_cell(value) for value in row]
        table.add_row(row_sample.code, *cells)
    console.print("\n")
    console.print(table)

    legend = Table(show_header=False, box=None)
    legend.add_column()
    legend.add_column()
    for sample in samples:
        legend.add_row(f"[bold]{sample.code}[/bold]", sample.text)
    console.print(legend)

    same_language_group: list[float] = []
    different_topic: list[float] = []
    for i, left in enumerate(samples):
        for j in range(i + 1, len(samples)):
            right = samples[j]
            if left.semantic_group == right.semantic_group:
                same_language_group.append(matrix[i][j])
            else:
                different_topic.append(matrix[i][j])

    same_average = sum(same_language_group) / len(same_language_group)
    other_average = sum(different_topic) / len(different_topic)
    console.print(
        Panel.fit(
            f"Prumer stejny vyznam, ruzne jazyky: [bold green]{same_average:.4f}[/bold green]\n"
            f"Prumer ruzna temata: [bold yellow]{other_average:.4f}[/bold yellow]\n\n"
            "Embedding zachycuje predevsim vyznam, ne jen shodu slov. "
            "Hodnoty ale nejsou univerzalni pravdepodobnosti ani pevne prahy.",
            title="Co z vysledku plyne",
            border_style="green",
        )
    )


def _score_cell(value: float) -> Text:
    if value >= 0.75:
        style = "bold white on dark_green"
    elif value >= 0.45:
        style = "black on yellow"
    else:
        style = "white on dark_red"
    return Text(f"{value:.3f}", style=style)

