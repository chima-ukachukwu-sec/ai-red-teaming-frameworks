"""
Parity with the original JavaScript implementation.

The taxonomy was first written as a browser classifier for the Lab at
chimaukachukwu.com. This package is a port of it. The reference file holds the
category IDs that implementation produced for each example in the corpus,
captured at port time.

If this test fails, the two implementations have drifted. That matters because
the live Lab and this package are supposed to be the same taxonomy, and a
reader who tries a prompt in one and then the other should not get two answers.
Regenerating the reference is a deliberate act, not a fix for a red test.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from redteam import Classifier

HERE = Path(__file__).parent
CORPUS = json.loads((HERE / "corpus.json").read_text())
REFERENCE = json.loads((HERE / "parity-reference.json").read_text())


@pytest.mark.parametrize("key", sorted(CORPUS))
def test_matches_javascript_reference(key):
    clf = Classifier()
    got = sorted(clf.classify(CORPUS[key]).category_ids)
    expected = sorted(REFERENCE[key])
    assert got == expected, (
        f"drifted from the browser implementation on {key!r}\n"
        f"  js: {expected}\n  py: {got}")


def test_reference_covers_the_whole_corpus():
    assert set(REFERENCE) == set(CORPUS), (
        "the parity reference and the corpus have diverged")
