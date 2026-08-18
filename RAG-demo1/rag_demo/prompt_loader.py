from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

from rag_demo.models import SkillConfig


@dataclass(frozen=True)
class PromptBundle:
    directory: Path
    config: SkillConfig
    skill_markdown: str
    prompt_markdown: str

    def section(self, name: str) -> str:
        pattern = re.compile(
            rf"^##\s+{re.escape(name)}\s*$\n(.*?)(?=^##\s+|\Z)",
            flags=re.MULTILINE | re.DOTALL | re.IGNORECASE,
        )
        match = pattern.search(self.prompt_markdown)
        if not match:
            raise ValueError(
                f"V {self.directory / 'prompt.md'} chybí sekce '## {name}'."
            )
        return match.group(1).strip()


def load_prompt_bundle(directory: Path) -> PromptBundle:
    skill_path = directory / "skill.md"
    prompt_path = directory / "prompt.md"
    skill_text = skill_path.read_text(encoding="utf-8")
    prompt_text = prompt_path.read_text(encoding="utf-8")
    frontmatter, skill_body = _split_frontmatter(skill_text, skill_path)
    config = SkillConfig.model_validate(yaml.safe_load(frontmatter))

    bundle = PromptBundle(directory, config, skill_body, prompt_text)
    bundle.section("QUERY_REWRITE")
    bundle.section("ANSWER")
    if config.strategy == "rerank":
        bundle.section("RERANK")
    return bundle


def _split_frontmatter(text: str, path: Path) -> tuple[str, str]:
    match = re.match(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", text, re.DOTALL)
    if not match:
        raise ValueError(f"{path} musí začínat YAML front matter mezi ---.")
    return match.group(1), match.group(2).strip()

