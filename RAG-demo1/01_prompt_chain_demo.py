"""Controlled four-step RAG prompt chain using the OpenAI Agents SDK."""

from __future__ import annotations

import asyncio
import json
import os
import re
from datetime import date
from pathlib import Path
from typing import Literal

from agents import Agent, Runner
from dotenv import load_dotenv
from pydantic import BaseModel


ROOT = Path(__file__).resolve().parent
PROMPT_DIR = ROOT / "prompts" / "prompt_chain"
load_dotenv(ROOT / ".env")


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"V souboru .env chybí proměnná {name}.")
    return value


def require_positive_int(name: str) -> int:
    raw = require_env(name)
    try:
        value = int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} musí být celé číslo, ne {raw!r}.") from exc
    if value < 1:
        raise RuntimeError(f"{name} musí být větší než nula.")
    return value


OPENAI_MODEL = require_env("OPENAI_MODEL")
USER_QUERY = require_env("USER_QUERY")
USER_ROLE = require_env("USER_ROLE")
CURRENT_DATE = require_env("CURRENT_DATE")
JURISDICTION = require_env("JURISDICTION")
DOCUMENT_STATUS = require_env("DOCUMENT_STATUS")
TOP_K = require_positive_int("TOP_K")

# Agents SDK načte klíč z prostředí. Tato kontrola pouze vytvoří srozumitelnou chybu.
require_env("OPENAI_API_KEY")


class NormalizedQuery(BaseModel):
    status: Literal["ok", "needs_clarification"]
    intent: str
    document: str
    channel: str
    consent: str
    time_scope: str
    normalized_query: str
    missing_information: list[str]


class RetrievalFilters(BaseModel):
    valid_on: str
    jurisdiction: str
    access_group: str
    status: str


class RetrievalPlan(BaseModel):
    queries: list[str]
    filters: RetrievalFilters
    top_k: int


class EvidenceItem(BaseModel):
    claim: str
    document_id: str
    section: str
    valid_from: str
    relevance: float


class EvidenceSelection(BaseModel):
    coverage: Literal["sufficient", "insufficient", "conflict"]
    evidence: list[EvidenceItem]
    conflicts: list[str]
    missing_evidence: list[str]


class FinalAnswer(BaseModel):
    answer: str
    recommended_steps: list[str]
    sources: list[str]
    confidence: Literal["vysoká", "střední", "nízká"]
    confidence_reason: str


# Fiktivní dokumenty pro školící demonstraci.
DOCUMENTS = [
    {
        "document_id": "SEC-EMAIL-04",
        "title": "Bezpečné předávání klientských dokumentů",
        "section": "§3.1",
        "text": (
            "Bankovní výpisy a další klientské dokumenty lze odesílat pouze "
            "schválenými bankovními kanály. Odeslání na soukromou e-mailovou "
            "adresu zaměstnance nebo klienta je zakázáno."
        ),
        "valid_from": "2025-01-01",
        "valid_to": None,
        "jurisdiction": "CZ",
        "status": "valid",
        "access_groups": ["branch_advisor", "compliance"],
        "tags": ["výpis", "e-mail", "komunikační kanál"],
    },
    {
        "document_id": "DPO-11",
        "title": "Souhlas klienta a bezpečnostní opatření",
        "section": "§5.2",
        "text": (
            "Souhlas klienta nenahrazuje povinná bezpečnostní opatření a "
            "neopravňuje zaměstnance použít neschválený komunikační kanál."
        ),
        "valid_from": "2024-06-01",
        "valid_to": None,
        "jurisdiction": "CZ",
        "status": "valid",
        "access_groups": ["branch_advisor", "compliance"],
        "tags": ["souhlas", "klient", "bezpečnost"],
    },
    {
        "document_id": "OLD-EMAIL-02",
        "title": "Výjimky pro elektronickou komunikaci",
        "section": "§2.4",
        "text": "Vedoucí pobočky může ve výjimečném případě povolit jiný kanál.",
        "valid_from": "2020-01-01",
        "valid_to": "2022-12-31",
        "jurisdiction": "CZ",
        "status": "archived",
        "access_groups": ["branch_advisor", "compliance"],
        "tags": ["výjimka", "e-mail"],
    },
]


def load_prompt(filename: str) -> str:
    path = PROMPT_DIR / filename
    if not path.is_file():
        raise RuntimeError(f"Prompt nebyl nalezen: {path}")
    return path.read_text(encoding="utf-8")


def tokens(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[\wá-ž]+", text.casefold())
        if len(token) > 2
    }


def retrieve_documents(plan: RetrievalPlan) -> list[dict]:
    """Tiny deterministic retriever used only for the training demo."""

    valid_on = date.fromisoformat(plan.filters.valid_on)
    query_tokens = tokens(" ".join(plan.queries))
    ranked: list[tuple[float, dict]] = []

    for document in DOCUMENTS:
        if document["status"] != plan.filters.status:
            continue
        if document["jurisdiction"] != plan.filters.jurisdiction:
            continue
        if plan.filters.access_group not in document["access_groups"]:
            continue

        valid_from = date.fromisoformat(document["valid_from"])
        valid_to = (
            date.fromisoformat(document["valid_to"])
            if document["valid_to"]
            else None
        )
        if valid_on < valid_from or (valid_to and valid_on > valid_to):
            continue

        searchable = " ".join(
            [document["title"], document["text"], " ".join(document["tags"])]
        )
        document_tokens = tokens(searchable)
        overlap = len(query_tokens & document_tokens)
        score = overlap / max(len(query_tokens), 1)
        if score > 0:
            ranked.append((score, document))

    ranked.sort(key=lambda item: item[0], reverse=True)
    return [
        {**document, "retrieval_score": round(score, 3)}
        for score, document in ranked[: plan.top_k]
    ]


def validate_evidence(
    selection: EvidenceSelection, retrieved_documents: list[dict]
) -> EvidenceSelection:
    """Reject evidence that was not returned by the retriever."""

    allowed = {
        (document["document_id"], document["section"])
        for document in retrieved_documents
    }
    valid_evidence = [
        item
        for item in selection.evidence
        if (item.document_id, item.section) in allowed
        and 0.0 <= item.relevance <= 1.0
    ]

    rejected_count = len(selection.evidence) - len(valid_evidence)
    missing = list(selection.missing_evidence)
    coverage = selection.coverage

    if rejected_count:
        missing.append(
            f"Aplikace odmítla {rejected_count} důkazů mimo retrieval výsledek."
        )
        coverage = "insufficient"
    if coverage == "sufficient" and not valid_evidence:
        missing.append("Nebyl nalezen žádný validní přímý důkaz.")
        coverage = "insufficient"

    return selection.model_copy(
        update={
            "coverage": coverage,
            "evidence": valid_evidence,
            "missing_evidence": missing,
        }
    )


def validate_final_sources(
    answer: FinalAnswer, selection: EvidenceSelection
) -> FinalAnswer:
    """Keep only citations backed by validated evidence."""

    allowed = {
        f"[{item.document_id}, {item.section}]" for item in selection.evidence
    }
    sources = [source for source in answer.sources if source in allowed]
    return answer.model_copy(update={"sources": sources})


def print_stage(title: str, value: BaseModel | list[dict]) -> None:
    print(f"\n{'=' * 16} {title} {'=' * 16}")
    if isinstance(value, BaseModel):
        print(value.model_dump_json(indent=2))
    else:
        print(json.dumps(value, ensure_ascii=False, indent=2))


def render_final(answer: FinalAnswer) -> str:
    steps = "\n".join(
        f"{index}. {step}" for index, step in enumerate(answer.recommended_steps, 1)
    )
    sources = "\n".join(f"- {source}" for source in answer.sources)
    return (
        f"## Odpověď\n{answer.answer}\n\n"
        f"## Doporučený postup\n{steps or '- Bez dalšího kroku'}\n\n"
        f"## Zdroje\n{sources or '- Bez zdrojů'}\n\n"
        f"## Jistota\n{answer.confidence}: {answer.confidence_reason}"
    )


async def main() -> None:
    normalizer = Agent(
        name="1 - Query normalizer",
        model=OPENAI_MODEL,
        instructions=load_prompt("01_normalize.md"),
        output_type=NormalizedQuery,
    )
    normalized_result = await Runner.run(
        normalizer,
        json.dumps(
            {
                "user_query": USER_QUERY,
                "user_role": USER_ROLE,
                "current_date": CURRENT_DATE,
            },
            ensure_ascii=False,
        ),
    )
    normalized = normalized_result.final_output
    print_stage("1. NORMALIZACE", normalized)

    if normalized.status == "needs_clarification":
        print("\nŘetězec zastaven: je nutné upřesnit dotaz.")
        for item in normalized.missing_information:
            print(f"- {item}")
        return

    planner = Agent(
        name="2 - Retrieval planner",
        model=OPENAI_MODEL,
        instructions=load_prompt("02_plan_retrieval.md"),
        output_type=RetrievalPlan,
    )
    plan_result = await Runner.run(
        planner,
        json.dumps(
            {
                "normalized_query": normalized.model_dump(),
                "required_filters": {
                    "valid_on": CURRENT_DATE,
                    "jurisdiction": JURISDICTION,
                    "access_group": USER_ROLE,
                    "status": DOCUMENT_STATUS,
                },
                "maximum_top_k": TOP_K,
            },
            ensure_ascii=False,
        ),
    )
    plan = plan_result.final_output

    # Aplikační politika má přednost před modelem: filtry nelze promptem rozvolnit.
    plan = plan.model_copy(
        update={
            "filters": RetrievalFilters(
                valid_on=CURRENT_DATE,
                jurisdiction=JURISDICTION,
                access_group=USER_ROLE,
                status=DOCUMENT_STATUS,
            ),
            "top_k": min(max(plan.top_k, 1), TOP_K),
            "queries": plan.queries[:3],
        }
    )
    if not plan.queries:
        raise RuntimeError("Retrieval plán neobsahuje žádný dotaz.")
    print_stage("2. RETRIEVAL PLÁN", plan)

    retrieved_documents = retrieve_documents(plan)
    print_stage("RETRIEVED DOCUMENTS", retrieved_documents)

    selector = Agent(
        name="3 - Evidence selector",
        model=OPENAI_MODEL,
        instructions=load_prompt("03_select_evidence.md"),
        output_type=EvidenceSelection,
    )
    evidence_result = await Runner.run(
        selector,
        json.dumps(
            {
                "normalized_query": normalized.model_dump(),
                "retrieved_documents": retrieved_documents,
            },
            ensure_ascii=False,
        ),
    )
    evidence = validate_evidence(
        evidence_result.final_output,
        retrieved_documents,
    )
    print_stage("3. VÝBĚR DŮKAZŮ", evidence)

    synthesizer = Agent(
        name="4 - Answer synthesizer",
        model=OPENAI_MODEL,
        instructions=load_prompt("04_synthesize_answer.md"),
        output_type=FinalAnswer,
    )
    answer_result = await Runner.run(
        synthesizer,
        json.dumps(
            {
                "original_query": USER_QUERY,
                "evidence_selection": evidence.model_dump(),
            },
            ensure_ascii=False,
        ),
    )
    answer = validate_final_sources(answer_result.final_output, evidence)

    print("\n" + "=" * 16 + " 4. FINÁLNÍ ODPOVĚĎ " + "=" * 16)
    print(render_final(answer))


if __name__ == "__main__":
    asyncio.run(main())
