"""Tests für die Batch-Filterung (ohne REAPER – reine Auswahl-Logik)."""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.batch import select_cases, parse_args

CASES = [
    {"genre": "metal_mid"},
    {"genre": "blues_rock"},
    {"genre": "blues_shuffle"},
    {"genre": "funk"},
]


def test_no_filter_returns_all():
    assert select_cases(CASES, []) == CASES


def test_filter_matches_substring():
    # "blues" matcht blues_rock UND blues_shuffle – schneller Einzel-/Hörtest
    assert select_cases(CASES, ["blues"]) == [
        {"genre": "blues_rock"}, {"genre": "blues_shuffle"}]


def test_filter_exact_genre():
    assert select_cases(CASES, ["funk"]) == [{"genre": "funk"}]


def test_filter_no_match_returns_empty():
    assert select_cases(CASES, ["jazz"]) == []


def test_parse_args_seed_override():
    # --seed N übersteuert den Testfall-Seed (andere Interpretation)
    assert parse_args(["blues", "--seed", "55"]) == (["blues"], 55, None)
    assert parse_args(["--seed=7", "funk"]) == (["funk"], 7, None)
    assert parse_args([]) == ([], None, None)
    assert parse_args(["funk"]) == (["funk"], None, None)


def test_parse_args_ending():
    # --ending taper|fill steuert die Schluss-Konvention (A/B-Hörtest)
    assert parse_args(["metal_mid", "--ending", "fill"]) == (["metal_mid"], None, "fill")
    assert parse_args(["metal_mid", "--ending", "taper"]) == (["metal_mid"], None, "taper")
