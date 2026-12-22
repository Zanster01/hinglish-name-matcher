"""HinglishNameMatcher — Indian name dedupe (stdlib only, offline)."""
from .core import (DEFAULT_THRESHOLD, Cluster, cluster_names, is_match,
                   match_score, normalize_name, phonetic_key)

__version__ = "0.1.0"
__all__ = ["DEFAULT_THRESHOLD", "Cluster", "cluster_names", "is_match",
           "match_score", "normalize_name", "phonetic_key", "__version__"]
