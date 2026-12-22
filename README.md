# HinglishNameMatcher 🇮🇳

**"RAMESH KUMAR", "Ramesh Kr.", "रमेश कुमार", "Kumar Ramesh" → one person.**

Every Indian database has the same person five times: ALL-CAPS from one form,
abbreviated from another, surname-first from a third, transliterated
differently in a fourth. Generic dedupe tools (built for English names) miss
exactly these variants. HinglishNameMatcher is a small, offline, stdlib-only
Python library + CLI that normalises Indian name spellings, scores pairs, and
clusters duplicates — with a synthetic benchmark so the accuracy claim is
measured, not vibes.

Built by [Tushar Parihar](https://github.com/Zanster01) · Python 3.10+ · zero
dependencies · MIT

## Quick start

```bash
git clone https://github.com/Zanster01/hinglish-name-matcher
cd hinglish-name-matcher

python3 -m hinglish_name_matcher demo
python3 -m hinglish_name_matcher match "RAMESH KUMAR" "Ramesh Kr."
python3 -m hinglish_name_matcher dedupe examples/names.csv
python3 -m hinglish_name_matcher benchmark
python3 -m unittest discover -s tests   # 22 tests
```

Or as a library:

```python
from hinglish_name_matcher import match_score, cluster_names

match_score("Mohammad Zafar", "Md. Jafar")      # 0.97
match_score("Ramesh Kumar", "Suresh Kumar")     # 0.75 -> no match
cluster_names(["RAMESH KUMAR", "Ramesh Kr.", "R. Kumar", "Suresh Kumar"])
# -> 2 clusters
```

Open `demo.html` in any browser for an offline interactive demo (no server,
no network).

## Demo output

```
$ python3 -m hinglish_name_matcher demo
17 names -> 6 clusters (threshold 0.82)

[1] anil verma  (2 spellings)
    1.00  Anil Verma
    0.97  Anil Warma
[2] mohammad jafar  (3 spellings)
    1.00  Md. Jafar
    0.97  Mohammad Zafar
    0.97  Mohd Zafar
[3] neha guptta  (2 spellings)
    0.97  Neha Gupta
    1.00  Neha Guptta
[4] priya sharma  (3 spellings)
    0.93  P. Sharma
    1.00  PRIYA SHARMA
    1.00  Priya Sharma
[5] ramesh kumar  (5 spellings)
    1.00  Kumar Ramesh
    0.93  R. Kumar
    1.00  RAMESH KUMAR
    1.00  Ramesh Kr.
    1.00  रमेश कुमार
[6] suresh kumar  (2 spellings)
    1.00  SURESH KR
    1.00  Suresh Kumar
```

Note what did **not** merge: Ramesh Kumar and Suresh Kumar stay separate
(score 0.75), even though both share the surname and the `-esh` ending.

## How it works

1. **Normalise** — lowercase, strip punctuation/honorifics (`Shri`, `Smt.`),
   expand abbreviations (`Kr.` → `kumar`, `Md./Mohd` → `mohammad`,
   `Ch.` → `chandra`), map common Devanagari tokens (रमेश → `ramesh`) via a
   built-in dictionary.
2. **Phonetic key** — collapse Hindi/Urdu transliteration spellings:
   `ph`/`f`, `v`/`w`, `z`/`j`, `sh`/`s`, `ee`/`i`, `oo`/`u`, doubled letters,
   `er`/`ar` (Verma/Warma).
3. **Score** — order-insensitive token alignment (so surname-first records
   match), initials score 0.85 against a matching full token, phonetic-equal
   tokens 0.94, otherwise Levenshtein ratio. Symmetric average in [0, 1].
4. **Cluster** — union-find over pairs at or above the threshold
   (default 0.82, tunable with `--threshold`).

Input for `dedupe`: a `.txt` file (one name per line) or a `.csv` with a
`name` column (other columns are ignored — matching is name-only).

## Benchmark (synthetic, read the caveat)

```
$ python3 -m hinglish_name_matcher benchmark
rows=305 people=60 threshold=0.82 precision=0.952 recall=0.982 f1=0.967 (TP=614 FP=31 FN=11)
```

305 generated rows for 60 fictional people, variants produced by the
transforms above (case, abbreviation, initial, order swap, respelling),
scored pairwise against ground truth.

**Honest caveat:** this benchmark is *optimistic*. Base people are chosen so
no two share both a surname and a first-name initial — otherwise an
initial-only record (`R. Kumar`) is genuinely ambiguous and no matcher could
resolve it from the name alone. Real data also has typos, missing surnames,
father's-name-as-surname, and genuinely different people with identical
names. Treat 0.95/0.98 as "the transforms are handled", not as a real-world
accuracy guarantee. Lower the threshold for recall, raise it for precision,
and review clusters before merging records that matter.

## Limitations

- **Name similarity is not identity.** Two different Ramesh Kumars will
  cluster together. Use phone/address/DOB as extra signals for real merges.
- **Initials are ambiguous** by nature (`R. Kumar` fits Ramesh, Rajesh,
  Rakesh…); they score high against any same-initial name with the same
  surname.
- **Devanagari support is a dictionary** of ~110 common tokens, not a
  general transliterator; unseen Devanagari names won't match Latin ones.
- **O(n²) clustering** — fine for thousands of rows; for lakhs, block first
  (e.g. by phonetic key of the last token). Blocking is on the roadmap.
- South-Indian initial conventions (initial = father's/village name) are
  handled only as generic initials, not semantically.
- All demo/benchmark people are **fictional**; no real personal data is used
  anywhere in this repo.

## Roadmap

- [ ] Address matching (Mohalla/Nagar/Sector variants)
- [ ] Blocking for large files + `--jobs` parallelism
- [ ] Larger labelled synthetic benchmark with hard negatives
- [ ] Optional HTTP API wrapper

## Tests

```bash
python3 -m unittest discover -s tests -v   # 22 tests, stdlib unittest
```

## License

MIT © 2026 Tushar Parihar
