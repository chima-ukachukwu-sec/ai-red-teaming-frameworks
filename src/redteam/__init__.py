"""
Adversarial prompt taxonomy and a deterministic classifier for it.

Sanitized: this package contains detection patterns, not working exploits.
"""

from .classifier import (Category, Classifier, Match, Result, TaxonomyError,
                         load_taxonomy)

__all__ = ["Classifier", "Category", "Match", "Result", "TaxonomyError",
           "load_taxonomy"]
__version__ = "0.1.0"
