"""Synthetic benchmark: generated name variants with known ground truth.

Every person below is fictional. Variants are produced by the transforms
real Indian databases apply (case, abbreviation, initial, order swap,
transliteration spelling). Base people are chosen so no two share both a
surname and a first-name initial — otherwise an initial-only record
(``R. Kumar``) is genuinely ambiguous and no matcher could resolve it.
That makes this benchmark *optimistic* versus messy real data; it measures
whether the transforms are handled, not real-world accuracy.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from .core import DEFAULT_THRESHOLD, match_score

_FIRST = ["Ramesh", "Suresh", "Mahesh", "Dinesh", "Naresh", "Mukesh", "Rakesh",
          "Amit", "Sumit", "Rohit", "Mohit", "Anil", "Sunil", "Vijay", "Ajay",
          "Sanjay", "Rahul", "Arjun", "Krishna", "Gopal", "Mohan", "Sohan",
          "Kishore", "Ashok", "Vinod", "Pramod", "Manoj", "Pooja", "Priya",
          "Neha", "Kavita", "Savita", "Anjali", "Deepak", "Pradeep", "Sandeep",
          "Rajiv", "Sanjeev", "Mohammad", "Ahmad", "Zafar", "Phool", "Vikram",
          "Nikhil", "Harsh", "Yash", "Kunal", "Varun", "Tarun", "Manish"]
_LAST = ["Kumar", "Singh", "Sharma", "Verma", "Gupta", "Yadav", "Mishra",
         "Tiwari", "Pandey", "Dubey", "Chaudhary", "Chauhan", "Rathore",
         "Thakur", "Patel", "Shah", "Khan", "Prasad", "Chandra", "Nath",
         "Das", "Rai", "Jha", "Sinha", "Srivastava", "Agarwal", "Mehta",
         "Kapoor", "Malhotra", "Khanna", "Chopra", "Arora", "Bhatia",
         "Parihar", "Saxena", "Rastogi", "Kashyap", "Gautam", "Bhardwaj",
         "Tripathi", "Shukla", "Pathak", "Dixit", "Chaturvedi", "Awasthi",
         "Ali", "Hussain", "Ansari", "Qureshi", "Sheikh"]


def _respell(token: str) -> str:
    """One common transliteration respelling, or the token unchanged."""
    t = token.lower()
    for old, new in (("ph", "f"), ("ee", "i"), ("oo", "u"), ("aa", "a"),
                     ("v", "w"), ("z", "j"), ("sh", "s")):
        if old in t:
            return t.replace(old, new, 1).title()
    for i in range(len(t) - 1):               # double a consonant
        if t[i] not in "aeiou" and t[i] != t[i + 1]:
            return (t[:i + 1] + t[i] + t[i + 1:]).title()
    return token


def _variants(first: str, last: str, rng: random.Random) -> list[str]:
    variants = [f"{first} {last}", f"{first.upper()} {last.upper()}",
                f"{last} {first}", f"{first[0]}. {last}",
                f"{_respell(first)} {_respell(last)}"]
    if last == "Kumar":
        variants.append(f"{first} Kr.")
    if first == "Mohammad":
        variants.append(f"Md. {last}")
    rng.shuffle(variants)
    return variants


def generate(seed: int = 42, people: int = 120) -> list[tuple[str, int]]:
    """Return ``(name, person_id)`` rows; same id = same fictional person."""
    rng = random.Random(seed)
    combos = [(f, l) for f in _FIRST for l in _LAST]
    rng.shuffle(combos)
    chosen, seen = [], set()
    for first, last in combos:
        # Avoid genuinely ambiguous bases (see module docstring).
        keys = {(last, first[0]), (first, last[0])}
        if keys & seen:
            continue
        seen |= keys
        chosen.append((first, last))
        if len(chosen) == people:
            break
    rows: list[tuple[str, int]] = []
    for pid, (first, last) in enumerate(chosen):
        rows.extend((name, pid) for name in _variants(first, last, rng))
    rng.shuffle(rows)
    return rows


@dataclass
class BenchmarkResult:
    rows: int
    people: int
    threshold: float
    true_positives: int
    false_positives: int
    false_negatives: int

    @property
    def precision(self) -> float:
        d = self.true_positives + self.false_positives
        return self.true_positives / d if d else 0.0

    @property
    def recall(self) -> float:
        d = self.true_positives + self.false_negatives
        return self.true_positives / d if d else 0.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if p + r else 0.0

    def summary(self) -> str:
        return (f"rows={self.rows} people={self.people} "
                f"threshold={self.threshold:.2f} "
                f"precision={self.precision:.3f} recall={self.recall:.3f} "
                f"f1={self.f1:.3f} (TP={self.true_positives} "
                f"FP={self.false_positives} FN={self.false_negatives})")


def run_benchmark(seed: int = 42, people: int = 120,
                  threshold: float = DEFAULT_THRESHOLD) -> BenchmarkResult:
    """Pairwise precision/recall over all generated row pairs."""
    rows = generate(seed=seed, people=people)
    tp = fp = fn = 0
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            same = rows[i][1] == rows[j][1]
            predicted = match_score(rows[i][0], rows[j][0]) >= threshold
            if predicted and same:
                tp += 1
            elif predicted:
                fp += 1
            elif same:
                fn += 1
    return BenchmarkResult(rows=len(rows), people=people, threshold=threshold,
                           true_positives=tp, false_positives=fp,
                           false_negatives=fn)
