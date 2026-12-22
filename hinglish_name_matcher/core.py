"""Indian name normalisation, scoring and clustering (stdlib only).

Designed for the variants seen in Indian databases: ALL-CAPS vs Title Case,
abbreviations (``Kr.``), initials (``R. Kumar``), surname-first order swaps,
common Hindi/Urdu transliteration spellings (``ph``/``f``, ``ee``/``i``,
``v``/``w``, ``z``/``j``, doubled letters) and a small Devanagari dictionary
for very common name tokens.

This is a *similarity* tool, not identity proof: two different people can
share a name, and initials are inherently ambiguous. See README limitations.
"""
from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from dataclasses import dataclass, field

__all__ = ["normalize_name", "phonetic_key", "match_score", "is_match",
           "cluster_names", "Cluster", "DEFAULT_THRESHOLD"]

DEFAULT_THRESHOLD = 0.82

_HONORIFICS = {"shri", "sri", "mr", "mrs", "ms", "miss", "dr", "late", "smt"}
# 'kumari'/'devi' are real name tokens in many records, so they are kept.

_ABBREVIATIONS = {
    "kr": "kumar", "ku": "kumar", "kma": "kumar",
    "ch": "chandra", "chd": "chandra",
    "md": "mohammad", "mohd": "mohammad", "muhammad": "mohammad",
    "mohammed": "mohammad", "mohamed": "mohammad", "muhammed": "mohammad",
    "ahmd": "ahmad", "ahmed": "ahmad",
    "sngh": "singh", "sinh": "singh",
    "prsd": "prasad", "pr": "prasad",
    "devi": "devi", "bai": "bai",
    "st": "saint",
}

# Common Devanagari name tokens -> the Latin spelling most databases use.
# Deliberately a small dictionary, not a general transliterator.
_DEVANAGARI = {
    "रमेश": "ramesh", "सुरेश": "suresh", "राजेश": "rajesh", "महेश": "mahesh",
    "दिनेश": "dinesh", "नरेश": "naresh", "मुकेश": "mukesh", "राकेश": "rakesh",
    "अमित": "amit", "सुमित": "sumit", "रोहित": "rohit", "मोहित": "mohit",
    "अनिल": "anil", "सुनील": "sunil", "विजय": "vijay", "अजय": "ajay",
    "संजय": "sanjay", "राहुल": "rahul", "अर्जुन": "arjun", "कृष्ण": "krishna",
    "राम": "ram", "श्याम": "shyam", "गोपाल": "gopal", "मोहन": "mohan",
    "सोहन": "sohan", "किशोर": "kishore", "अशोक": "ashok", "विनोद": "vinod",
    "प्रमोद": "pramod", "मनोज": "manoj", "सरोज": "saroj", "पूजा": "pooja",
    "प्रिया": "priya", "नेहा": "neha", "स्नेहा": "sneha", "कविता": "kavita",
    "सविता": "savita", "अंजली": "anjali", "दीपक": "deepak", "प्रदीप": "pradeep",
    "संदीप": "sandeep", "कुलदीप": "kuldeep", "राजीव": "rajiv", "संजीव": "sanjeev",
    "कुमार": "kumar", "सिंह": "singh", "शर्मा": "sharma", "वर्मा": "verma",
    "गुप्ता": "gupta", "यादव": "yadav", "मिश्रा": "mishra", "तिवारी": "tiwari",
    "पांडेय": "pandey", "दुबे": "dubey", "चौधरी": "chaudhary", "चौहान": "chauhan",
    "राठौर": "rathore", "ठाकुर": "thakur", "पटेल": "patel", "शाह": "shah",
    "खान": "khan", "अहमद": "ahmad", "मोहम्मद": "mohammad", "अली": "ali",
    "हुसैन": "hussain", "प्रसाद": "prasad", "देवी": "devi", "कुमारी": "kumari",
    "चंद्र": "chandra", "चन्द्र": "chandra", "नाथ": "nath", "लाल": "lal",
    "दास": "das", "राय": "rai", "झा": "jha", "सिन्हा": "sinha",
    "श्रीवास्तव": "srivastava", "अग्रवाल": "agarwal", "मेहता": "mehta",
    "कपूर": "kapoor", "मल्होत्रा": "malhotra", "खन्ना": "khanna",
    "चोपड़ा": "chopra", "अरोड़ा": "arora", "भाटिया": "bhatia",
    "परीहार": "parihar", "सक्सेना": "saxena", "रस्तोगी": "rastogi",
    "कश्यप": "kashyap", "गौतम": "gautam", "भारद्वाज": "bhardwaj",
    "त्रिपाठी": "tripathi", "शुक्ला": "shukla", "पाठक": "pathak",
    "दीक्षित": "dixit", "चतुर्वेदी": "chaturvedi", "अवस्थी": "awasthi",
}


@lru_cache(maxsize=8192)
def _tokens(name: str) -> tuple[str, ...]:
    if not isinstance(name, str):
        raise TypeError("name must be a string")
    text = unicodedata.normalize("NFKC", name).strip().lower()
    text = text.replace("-", " ").replace("_", " ").replace("/", " ")
    text = re.sub(r"[^\w\s\u0900-\u097F]", " ", text, flags=re.UNICODE)
    out: list[str] = []
    for tok in text.split():
        tok = _DEVANAGARI.get(tok, tok)
        tok = unicodedata.normalize("NFKD", tok)
        tok = "".join(c for c in tok if not unicodedata.combining(c))
        if tok:
            out.append(_ABBREVIATIONS.get(tok, tok))
    # Drop honorifics only if a real name remains afterwards.
    kept = [t for t in out if t not in _HONORIFICS]
    return tuple(kept if kept else out)


def normalize_name(name: str) -> str:
    """Return the normalised form, e.g. ``'Shri RAMESH Kr.' -> 'ramesh kumar'``."""
    return " ".join(_tokens(name))


def phonetic_key(token: str) -> str:
    """Collapse common Hindi/Urdu transliteration spellings of one token.

    ``phool``/``fool``, ``vijay``/``wijay``, ``pooja``/``puja``,
    ``zafar``/``jafar`` and doubled letters map to the same key.
    """
    t = token.lower()
    for old, new in (("ph", "f"), ("bh", "b"), ("dh", "d"), ("th", "t"),
                     ("gh", "g"), ("kh", "k"), ("jh", "j"), ("chh", "ch"),
                     ("sh", "s"), ("zh", "j"), ("w", "v"), ("z", "j"),
                     ("q", "k"), ("ee", "i"), ("oo", "u"), ("aa", "a"),
                     ("ai", "e"), ("au", "o"), ("er", "ar"), ("y", "i")):
        t = t.replace(old, new)
    t = re.sub(r"(.)\1+", r"\1", t)          # doubled letters
    t = re.sub(r"h(?=[bcdfgjklmnpqrstv])", "", t)  # stray aspirate h
    if len(t) > 3 and t.endswith("a"):
        t = t[:-1]                            # Rama/Ram, Krishna/Krishn-ish
    return t


def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1,
                           prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


@lru_cache(maxsize=16384)
def _token_score(a: str, b: str) -> float:
    if a == b:
        return 1.0
    if len(a) == 1 or len(b) == 1:            # initial vs full token
        return 0.85 if a[0] == b[0] else 0.0
    if phonetic_key(a) == phonetic_key(b):
        return 0.94
    ratio = 1.0 - _levenshtein(a, b) / max(len(a), len(b))
    # Prefix truncation, e.g. 'mohd' already expanded; 'raj' vs 'rajesh' is
    # weak evidence on its own, so cap it.
    if a.startswith(b) or b.startswith(a):
        ratio = max(ratio, 0.72)
    return ratio


def match_score(name_a: str, name_b: str) -> float:
    """Similarity in [0, 1]. Order-insensitive; initials/abbreviations aware.

    >>> round(match_score("RAMESH KUMAR", "Ramesh Kr."), 2)
    1.0
    >>> match_score("Kumar Ramesh", "Ramesh Kumar")
    1.0
    >>> match_score("Ramesh Kumar", "Suresh Kumar") < 0.82
    True
    """
    a, b = _tokens(name_a), _tokens(name_b)
    if not a or not b:
        return 0.0
    # Symmetric best-match average: each token is matched to its best
    # counterpart, so word order does not matter but extra/missing tokens
    # (e.g. a middle name present in only one record) still cost a little.
    def directional(src, dst):
        return sum(max(_token_score(s, d) for d in dst) for s in src) / len(src)
    return round((directional(a, b) + directional(b, a)) / 2, 4)


def is_match(name_a: str, name_b: str,
             threshold: float = DEFAULT_THRESHOLD) -> bool:
    return match_score(name_a, name_b) >= threshold


@dataclass
class Cluster:
    """One likely person: the distinct raw spellings that grouped together."""
    names: list[str] = field(default_factory=list)

    @property
    def canonical(self) -> str:
        """Most complete normalised spelling, in the cluster's majority
        word order (so a lone surname-first record does not label it)."""
        candidates = [normalize_name(n) for n in self.names if normalize_name(n)]
        if not candidates:
            return ""
        first_counts: dict[str, int] = {}
        for cand in candidates:
            first = cand.split()[0]
            first_counts[first] = first_counts.get(first, 0) + 1
        return max(candidates,
                   key=lambda s: (len(s.split()), first_counts[s.split()[0]],
                                  len(s)))


def cluster_names(names: list[str],
                  threshold: float = DEFAULT_THRESHOLD) -> list[Cluster]:
    """Group duplicate spellings with union-find over pairwise scores.

    O(n^2) pairwise comparison — fine for thousands of rows; for lakhs of
    rows add blocking (e.g. by phonetic key of the last token) first.
    Exact duplicate strings are collapsed before clustering.
    """
    unique = list(dict.fromkeys(n.strip() for n in names if n and n.strip()))
    parent = list(range(len(unique)))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i in range(len(unique)):
        for j in range(i + 1, len(unique)):
            if match_score(unique[i], unique[j]) >= threshold:
                parent[find(i)] = find(j)

    groups: dict[int, list[str]] = {}
    for i, name in enumerate(unique):
        groups.setdefault(find(i), []).append(name)
    clusters = [Cluster(names=sorted(v)) for v in groups.values()]
    return sorted(clusters, key=lambda c: c.canonical)
