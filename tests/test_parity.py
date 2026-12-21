"""Compare Python category IDs with a saved browser reference.

The fixture records the browser implementation at port time. These tests
read both files locally. A change to the deployed site alone cannot affect
this comparison. Investigate mismatches before updating the reference.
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
