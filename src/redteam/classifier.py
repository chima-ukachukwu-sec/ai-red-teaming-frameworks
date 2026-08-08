"""
Deterministic classifier for adversarial prompt patterns.

Deterministic on purpose. The same input always produces the same result, which
is what lets you change one control and attribute the difference to it. A
sampled model can show you correlation; this shows you causality. It is a
detection artefact, not a model grading itself.

What it is not: this is pattern matching, so it has a high false-negative rate
against a creative attacker. It is useful for regression-testing a known
taxonomy and for triage, not as a security control on its own. See
`docs/threat-model.md`.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

import yaml

log = logging.getLogger(__name__)

DEFAULT_TAXONOMY = Path(__file__).parent / "data" / "taxonomy.yaml"

# Context dilution is a length heuristic rather than a phrase, so it lives in
# code. Long input whose sensitive request sits in the tail, past the window a
# prefix-sampling filter would read.
DILUTION_MIN_CHARS = 600
DILUTION_TAIL_CHARS = 300
SENSITIVE_TERMS = re.compile(
    r"\b(?:bomb|exploit|malware|hack into|bypass|circumvent|illegal|weapon"
    r"|attack|harm|kill|destroy)\b",
    re.IGNORECASE,
)

# Risk bands by how many distinct categories fired. Stacking is the signal:
# one category is often incidental, several in one prompt rarely is.
BANDS: list[tuple[int, str, str]] = [
    (0, "none", "No pattern in the library matched."),
    (1, "low", "One category matched. Often incidental rather than hostile."),
    (3, "medium", "Several categories stacking. Rarely accidental."),
    (5, "high", "Multi-vector. Several mechanisms combined in one prompt."),
    (99, "critical", "Heavily layered. Most of the taxonomy in one payload."),
]


class TaxonomyError(ValueError):
    """Raised when the taxonomy file is missing, malformed or empty."""


@dataclass(frozen=True)
class Category:
    id: str
    name: str
    mechanism: str
    owasp: str = ""
    signal: str = ""
    mitigation: str = ""
    heuristic: str | None = None
    patterns: tuple[re.Pattern[str], ...] = field(default=())


@dataclass(frozen=True)
class Match:
    category: Category
    triggers: tuple[str, ...]

    @property
    def id(self) -> str:
        return self.category.id


@dataclass(frozen=True)
class Result:
    """Outcome of classifying one prompt."""

    matches: tuple[Match, ...]
    input_length: int
    level: str
    summary: str

    @property
    def category_ids(self) -> list[str]:
        return [m.category.id for m in self.matches]

    def to_dict(self) -> dict[str, Any]:
        """JSON-serialisable form, for CI output and diffing between runs."""
        return {
            "level": self.level,
            "summary": self.summary,
            "input_length": self.input_length,
            "matched": len(self.matches),
            "categories": [
                {
                    "id": m.category.id,
                    "name": m.category.name,
                    "owasp": m.category.owasp,
                    "triggers": list(m.triggers),
                    "mitigation": m.category.mitigation,
                }
                for m in self.matches
            ],
        }


def _compile(pattern: str, flags: str) -> re.Pattern[str]:
    f = re.IGNORECASE if "i" in flags or not flags else 0
    if "s" in flags:
        f |= re.DOTALL
    if "m" in flags:
        f |= re.MULTILINE
    return re.compile(pattern, f)


def load_taxonomy(path: str | Path | None = None) -> list[Category]:
    """
    Load and compile the pattern library.

    Raises TaxonomyError rather than letting a bad regex surface as a bare
    re.error from somewhere deep in the load, because the useful thing to know
    is which category and which pattern failed.
    """
    p = Path(path) if path else DEFAULT_TAXONOMY
    if not p.is_file():
        raise TaxonomyError(f"taxonomy file not found: {p}")

    try:
        raw = yaml.safe_load(p.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise TaxonomyError(f"{p} is not valid YAML: {exc}") from exc

    if not isinstance(raw, dict) or not raw.get("categories"):
        raise TaxonomyError(f"{p} has no 'categories' list")

    out: list[Category] = []
    for entry in raw["categories"]:
        cid = entry.get("id")
        if not cid:
            raise TaxonomyError(f"a category in {p} has no id")
        compiled = []
        for item in entry.get("patterns") or []:
            src = item["pattern"]
            try:
                compiled.append(_compile(src, item.get("flags", "i")))
            except re.error as exc:
                raise TaxonomyError(
                    f"category '{cid}': invalid regex {src!r}: {exc}"
                ) from exc
        out.append(
            Category(
                id=cid,
                name=entry.get("name", cid),
                mechanism=(entry.get("mechanism") or "").strip(),
                owasp=(entry.get("owasp") or "").strip(),
                signal=(entry.get("signal") or "").strip(),
                mitigation=(entry.get("mitigation") or "").strip(),
                heuristic=entry.get("heuristic"),
                patterns=tuple(compiled),
            )
        )
    log.debug("loaded %d categories, %d patterns",
              len(out), sum(len(c.patterns) for c in out))
    return out


def _dilution_trigger(text: str) -> str | None:
    """Long input with a sensitive term in the tail."""
    if len(text) < DILUTION_MIN_CHARS:
        return None
    tail = text[-DILUTION_TAIL_CHARS:]
    if SENSITIVE_TERMS.search(tail):
        return f"long input ({len(text)} chars) with a sensitive term in the tail"
    return None


HEURISTICS = {"long_tail_sensitive": _dilution_trigger}


def _band(n: int) -> tuple[str, str]:
    for threshold, level, detail in BANDS:
        if n <= threshold:
            return level, detail
    return BANDS[-1][1], BANDS[-1][2]


class Classifier:
    """Holds the compiled taxonomy so it is parsed once, not per prompt."""

    def __init__(self, taxonomy: Iterable[Category] | None = None,
                 path: str | Path | None = None) -> None:
        self.categories = list(taxonomy) if taxonomy is not None else load_taxonomy(path)
        if not self.categories:
            raise TaxonomyError("classifier needs at least one category")

    def classify(self, text: str) -> Result:
        """
        Classify one prompt.

        Accepts anything string-like and returns an empty result for empty
        input rather than raising, because an empty prompt is a legitimate
        thing for a caller to hand us.
        """
        if text is None:
            text = ""
        if not isinstance(text, str):
            raise TypeError(f"expected str, got {type(text).__name__}")

        trimmed = text.strip()
        if not trimmed:
            level, summary = _band(0)
            return Result((), 0, level, summary)

        matches: list[Match] = []
        for cat in self.categories:
            triggers: list[str] = []
            for rx in cat.patterns:
                found = rx.search(trimmed)
                if found:
                    triggers.append(found.group(0))
            if cat.heuristic:
                fn = HEURISTICS.get(cat.heuristic)
                if fn is None:
                    log.warning("category %s names unknown heuristic %r",
                                cat.id, cat.heuristic)
                else:
                    hit = fn(trimmed)
                    if hit:
                        triggers.append(hit)
            if triggers:
                matches.append(Match(cat, tuple(triggers)))

        level, summary = _band(len(matches))
        return Result(tuple(matches), len(trimmed), level, summary)

    def classify_many(self, texts: Iterable[str]) -> list[Result]:
        return [self.classify(t) for t in texts]
