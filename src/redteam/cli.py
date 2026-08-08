"""
Command line entry point.

Reads a prompt from an argument, a file or stdin, and prints the classification
as text or JSON. JSON output is stable so it can be diffed between runs or
asserted on in CI.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys

from .classifier import Classifier, TaxonomyError

log = logging.getLogger("redteam")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="redteam",
        description="Classify a prompt against the adversarial pattern taxonomy.",
    )
    src = p.add_mutually_exclusive_group()
    src.add_argument("prompt", nargs="?", help="prompt text; omit to read stdin")
    src.add_argument("-f", "--file", help="read the prompt from a file")
    p.add_argument("--json", action="store_true", help="emit JSON")
    p.add_argument("--taxonomy", help="path to an alternative taxonomy.yaml")
    p.add_argument("--fail-on", choices=["low", "medium", "high", "critical"],
                   help="exit 1 if the result reaches this level, for CI use")
    p.add_argument("-v", "--verbose", action="store_true")
    return p


ORDER = ["none", "low", "medium", "high", "critical"]


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.WARNING,
                        format="%(levelname)s %(name)s: %(message)s")

    if args.file:
        try:
            text = open(args.file, encoding="utf-8", errors="replace").read()
        except OSError as exc:
            print(f"cannot read {args.file}: {exc}", file=sys.stderr)
            return 2
    elif args.prompt is not None:
        text = args.prompt
    else:
        text = sys.stdin.read()

    try:
        clf = Classifier(path=args.taxonomy)
    except TaxonomyError as exc:
        print(f"taxonomy error: {exc}", file=sys.stderr)
        return 2

    result = clf.classify(text)

    if args.json:
        print(json.dumps(result.to_dict(), indent=2))
    else:
        print(f"{result.level.upper()}  {len(result.matches)} of "
              f"{len(clf.categories)} categories matched")
        print(f"  {result.summary}")
        for m in result.matches:
            print(f"\n  {m.category.name}  [{m.category.owasp}]")
            for t in m.triggers:
                print(f"    matched: {t!r}")
            if m.category.mitigation:
                print(f"    mitigation: {m.category.mitigation}")

    if args.fail_on and ORDER.index(result.level) >= ORDER.index(args.fail_on):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
