"""Predpripravena data pro mezijazykovou demonstraci."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LanguageSample:
    code: str
    language: str
    text: str
    semantic_group: str


LANGUAGE_SAMPLES = [
    LanguageSample(
        "CZ",
        "čeština",
        "Klient si může změnit heslo v internetovém bankovnictví.",
        "password",
    ),
    LanguageSample(
        "EN",
        "angličtina",
        "The client can change the password in online banking.",
        "password",
    ),
    LanguageSample(
        "DE",
        "němčina",
        "Der Kunde kann das Passwort im Online-Banking ändern.",
        "password",
    ),
    LanguageSample(
        "CZ-DB",
        "čeština",
        "Databázový index zrychluje vyhledávání záznamů v tabulce.",
        "database",
    ),
    LanguageSample(
        "EN-GOLF",
        "angličtina",
        "The golf tournament starts early on Saturday morning.",
        "golf",
    ),
]

DEFAULT_TEXT_A = "Jak může klient změnit heslo v internetovém bankovnictví?"
DEFAULT_TEXT_B = "Postup pro nastavení nového přihlašovacího hesla klienta."
