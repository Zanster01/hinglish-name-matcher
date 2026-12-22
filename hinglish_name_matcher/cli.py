"""Command-line interface: ``python -m hinglish_name_matcher <command>``."""
from __future__ import annotations

import argparse
import csv
import sys

from .benchmark import run_benchmark
from .core import DEFAULT_THRESHOLD, cluster_names, match_score, normalize_name

DEMO_NAMES = [
    "RAMESH KUMAR", "Ramesh Kr.", "Kumar Ramesh", "R. Kumar", "रमेश कुमार",
    "Suresh Kumar", "SURESH KR", "Priya Sharma", "PRIYA SHARMA", "P. Sharma",
    "Mohammad Zafar", "Md. Jafar", "Mohd Zafar", "Anil Verma", "Anil Warma",
    "Neha Gupta", "Neha Guptta",
]


def _read_names(path: str) -> list[str]:
    """Read names from .txt (one per line) or .csv (a 'name' column, else col 1)."""
    with open(path, newline="", encoding="utf-8-sig") as fh:
        if path.lower().endswith(".csv"):
            rows = [r for r in csv.reader(fh) if r and any(c.strip() for c in r)]
            if not rows:
                return []
            header = [c.strip().lower() for c in rows[0]]
            if "name" in header:
                idx = header.index("name")
                return [r[idx].strip() for r in rows[1:] if len(r) > idx and r[idx].strip()]
            return [r[0].strip() for r in rows if r[0].strip()]
        return [line.strip() for line in fh
                if line.strip() and not line.startswith("#")]


def _print_clusters(names: list[str], threshold: float) -> None:
    clusters = cluster_names(names, threshold=threshold)
    print(f"{len(names)} names -> {len(clusters)} clusters "
          f"(threshold {threshold:.2f})")
    for i, cluster in enumerate(clusters, 1):
        print(f"\n[{i}] {cluster.canonical}  ({len(cluster.names)} spellings)")
        for name in cluster.names:
            score = match_score(name, cluster.canonical)
            print(f"    {score:.2f}  {name}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="hinglish-name-matcher",
        description="Dedupe Indian name spellings (synthetic demo data only).")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("match", help="score two names against each other")
    p.add_argument("name_a")
    p.add_argument("name_b")

    p = sub.add_parser("dedupe", help="cluster names from a .txt/.csv file")
    p.add_argument("file")
    p.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)

    p = sub.add_parser("benchmark", help="synthetic precision/recall report")
    p.add_argument("--people", type=int, default=60)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)

    p = sub.add_parser("demo", help="cluster the built-in fictional sample")
    p.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)

    args = parser.parse_args(argv)
    if args.command == "match":
        score = match_score(args.name_a, args.name_b)
        verdict = "MATCH" if score >= DEFAULT_THRESHOLD else "no match"
        print(f"{normalize_name(args.name_a)!r} vs "
              f"{normalize_name(args.name_b)!r}: score={score:.2f} ({verdict})")
    elif args.command == "dedupe":
        try:
            names = _read_names(args.file)
        except OSError as exc:
            print(f"error: cannot read {args.file}: {exc}", file=sys.stderr)
            return 2
        if not names:
            print("error: no names found in file", file=sys.stderr)
            return 2
        _print_clusters(names, args.threshold)
    elif args.command == "benchmark":
        print("Synthetic benchmark (fictional people, generated variants;")
        print("optimistic vs real data - see README limitations):")
        print(run_benchmark(seed=args.seed, people=args.people,
                            threshold=args.threshold).summary())
    elif args.command == "demo":
        _print_clusters(DEMO_NAMES, args.threshold)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
