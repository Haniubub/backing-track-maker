"""Tests for batch filtering (without REAPER – pure selection logic)."""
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
    # "blues" matches blues_rock AND blues_shuffle – quick single/listening test
    assert select_cases(CASES, ["blues"]) == [
        {"genre": "blues_rock"}, {"genre": "blues_shuffle"}]


def test_filter_exact_genre():
    assert select_cases(CASES, ["funk"]) == [{"genre": "funk"}]


def test_filter_no_match_returns_empty():
    assert select_cases(CASES, ["jazz"]) == []


def test_parse_args_seed_override():
    # --seed N overrides the test case seed (a different interpretation)
    assert parse_args(["blues", "--seed", "55"]) == (["blues"], 55, None)
    assert parse_args(["--seed=7", "funk"]) == (["funk"], 7, None)
    assert parse_args([]) == ([], None, None)
    assert parse_args(["funk"]) == (["funk"], None, None)


def test_parse_args_ending():
    # --ending taper|fill controls the ending convention (A/B listening test)
    assert parse_args(["metal_mid", "--ending", "fill"]) == (["metal_mid"], None, "fill")
    assert parse_args(["metal_mid", "--ending", "taper"]) == (["metal_mid"], None, "taper")
