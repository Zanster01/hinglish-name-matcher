import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from hinglish_name_matcher import (cluster_names, is_match, match_score,
                                   normalize_name, phonetic_key)
from hinglish_name_matcher.benchmark import generate, run_benchmark
from hinglish_name_matcher.cli import main


class TestNormalize(unittest.TestCase):
    def test_case_and_abbreviation(self):
        self.assertEqual(normalize_name("RAMESH Kr."), "ramesh kumar")

    def test_honorific_dropped(self):
        self.assertEqual(normalize_name("Shri Ramesh Kumar"), "ramesh kumar")
        self.assertEqual(normalize_name("Smt. Priya Sharma"), "priya sharma")

    def test_devanagari_dictionary(self):
        self.assertEqual(normalize_name("रमेश कुमार"), "ramesh kumar")

    def test_mohammad_variants(self):
        for variant in ("Md. Zafar", "Mohd Zafar", "Mohammed Zafar"):
            self.assertEqual(normalize_name(variant), "mohammad zafar")

    def test_punctuation_and_hyphen(self):
        self.assertEqual(normalize_name("  Ram-Kishore  Yadav "),
                         "ram kishore yadav")

    def test_empty(self):
        self.assertEqual(normalize_name("   "), "")
        self.assertEqual(match_score("", "Ramesh Kumar"), 0.0)


class TestPhonetic(unittest.TestCase):
    def test_transliteration_pairs(self):
        for a, b in [("phool", "fool"), ("vijay", "wijay"), ("pooja", "puja"),
                     ("zafar", "jafar"), ("gupta", "guptta"),
                     ("verma", "warma"), ("sharma", "sarma")]:
            self.assertEqual(phonetic_key(a), phonetic_key(b), (a, b))


class TestMatchScore(unittest.TestCase):
    def test_identical_after_normalise(self):
        self.assertEqual(match_score("RAMESH KUMAR", "Ramesh Kr."), 1.0)

    def test_order_swap(self):
        self.assertEqual(match_score("Kumar Ramesh", "Ramesh Kumar"), 1.0)

    def test_initial(self):
        self.assertTrue(is_match("R. Kumar", "Ramesh Kumar"))

    def test_devanagari_matches_latin(self):
        self.assertTrue(is_match("रमेश कुमार", "Ramesh Kumar"))

    def test_transliteration(self):
        self.assertTrue(is_match("Mohammad Zafar", "Md. Jafar"))
        self.assertTrue(is_match("Anil Verma", "Anil Warma"))

    def test_different_people_do_not_match(self):
        self.assertFalse(is_match("Ramesh Kumar", "Suresh Kumar"))
        self.assertFalse(is_match("Ramesh Kumar", "Ramesh Singh"))
        self.assertFalse(is_match("Priya Sharma", "Priya Verma"))
        self.assertFalse(is_match("Amit Gupta", "Sumit Gupta"))

    def test_score_bounds_and_symmetry(self):
        score = match_score("Ramesh Kumar", "Rames Kumar")
        self.assertTrue(0.0 <= score <= 1.0)
        self.assertEqual(score, match_score("Rames Kumar", "Ramesh Kumar"))


class TestCluster(unittest.TestCase):
    def test_clusters_variants(self):
        clusters = cluster_names(
            ["RAMESH KUMAR", "Ramesh Kr.", "R. Kumar", "Suresh Kumar",
             "Priya Sharma", "PRIYA SHARMA"])
        self.assertEqual(len(clusters), 3)
        sizes = sorted(len(c.names) for c in clusters)
        self.assertEqual(sizes, [1, 2, 3])

    def test_exact_duplicates_collapsed(self):
        clusters = cluster_names(["Neha Gupta", "Neha Gupta"])
        self.assertEqual(len(clusters), 1)
        self.assertEqual(len(clusters[0].names), 1)

    def test_empty_input(self):
        self.assertEqual(cluster_names([]), [])


class TestBenchmark(unittest.TestCase):
    def test_generate_is_deterministic(self):
        self.assertEqual(generate(seed=7, people=10),
                         generate(seed=7, people=10))

    def test_benchmark_quality_floor(self):
        # Small run for test speed; the CLI default is larger.
        result = run_benchmark(seed=42, people=25)
        self.assertGreater(result.rows, 100)
        self.assertGreaterEqual(result.precision, 0.90)
        self.assertGreaterEqual(result.recall, 0.85)


class TestCli(unittest.TestCase):
    def test_match_command(self):
        self.assertEqual(main(["match", "RAMESH KUMAR", "Ramesh Kr."]), 0)

    def test_demo_command(self):
        self.assertEqual(main(["demo"]), 0)

    def test_dedupe_missing_file(self):
        self.assertEqual(main(["dedupe", "no-such-file.csv"]), 2)


if __name__ == "__main__":
    unittest.main()
