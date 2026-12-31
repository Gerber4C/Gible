"""Exhaustive unit tests for S1/S2 primitives (drafted via DeepSeek-V4.1-Flash-1214, audited locally)."""

import itertools
from fractions import Fraction

import pytest

from semantics.std_defs import stopper_level_holding, suit_modern_ltc
from semantics.types import (
    bid_steps,
    expand_unordered_shape,
    match_holding_pattern,
    representative_holding,
    sort_lengths,
)


SUIT_MODERN_LTC_CASES = [
    ("", 0),
    ("A", 0),
    ("K", 1),
    ("Q", 1),
    ("J", 1),
    ("2", 1),
    ("AK", 0),
    ("AQ", Fraction(1, 2)),
    ("KQ", 1),
    ("A2", 1),
    ("K2", 1),
    ("Q2", 2),
    ("J9", 2),
    ("32", 2),
    ("AKQ", 0),
    ("AKQ2", 0),
    ("AK2", 1),
    ("KQT", 1),
    ("KQJ", 1),
    ("KQ2", 1),
    ("AQ2", Fraction(3, 2)),
    ("AQJ", Fraction(3, 2)),
    ("AQT", Fraction(3, 2)),
    ("AQ98", Fraction(3, 2)),
    ("AJT", Fraction(3, 2)),
    ("KJT", Fraction(3, 2)),
    ("AJT9", Fraction(3, 2)),
    ("KJT2", Fraction(3, 2)),
    ("AJ2", 2),
    ("A98", 2),
    ("KJ2", 2),
    ("K98", 2),
    ("QJT", 2),
    ("QJ2", 2),
    ("Q98", Fraction(5, 2)),
    ("QT9", Fraction(5, 2)),
    ("JT9", 3),
    ("987", 3),
    ("432", 3),
]


@pytest.mark.parametrize("holding, expected", SUIT_MODERN_LTC_CASES)
def test_suit_modern_ltc_exact_values(holding, expected):
    assert suit_modern_ltc(holding) == expected


STOPPER_BASE_CASES = [
    ("", Fraction(0)),
    ("Q", Fraction(0)),
    ("J2", Fraction(0)),
    ("T32", Fraction(0)),
    ("9432", Fraction(0)),
    ("K", Fraction(1, 2)),
    ("Q2", Fraction(1, 2)),
    ("J32", Fraction(1, 2)),
    ("T432", Fraction(1, 2)),
    ("65432", Fraction(1, 2)),
    ("A", Fraction(1)),
    ("K2", Fraction(1)),
    ("Q32", Fraction(1)),
    ("J432", Fraction(1)),
    ("T5432", Fraction(1)),
    ("765432", Fraction(1)),
    ("AK", Fraction(2)),
    ("AQ", Fraction(2)),
    ("AJ2", Fraction(2)),
    ("KJ2", Fraction(2)),
    ("QT32", Fraction(2)),
    ("J9432", Fraction(2)),
    ("KQ", Fraction(1)),
    ("AQJ", Fraction(2)),
    ("AKQ", Fraction(2)),
    ("T85432", Fraction(1)),
]


@pytest.mark.parametrize("holding, expected", STOPPER_BASE_CASES)
def test_stopper_level_holding_base_examples(holding, expected):
    assert stopper_level_holding(holding) == expected


RANKS_HIGH_TO_LOW = "AKQJT98765432"


def _all_rank_holdings():
    for size in range(len(RANKS_HIGH_TO_LOW) + 1):
        for combo in itertools.combinations(RANKS_HIGH_TO_LOW, size):
            yield "".join(combo)


def test_stopper_level_holding_exhaustive_levels_and_monotonicity():
    holdings = list(_all_rank_holdings())
    assert len(holdings) == 8192
    levels = {holding: stopper_level_holding(holding) for holding in holdings}
    allowed = {
        Fraction(0),
        Fraction(1, 2),
        Fraction(1),
        Fraction(2),
    }

    for holding in holdings:
        assert levels[holding] in allowed

    for holding in holdings:
        base_level = levels[holding]
        present = set(holding)
        for rank in RANKS_HIGH_TO_LOW:
            if rank not in present:
                new_holding = "".join(
                    r for r in RANKS_HIGH_TO_LOW if r in present or r == rank
                )
                assert levels[new_holding] >= base_level


BID_DENOMS = ("C", "D", "H", "S", "NT")
ALL_BIDS = tuple(
    f"{level}{denom}"
    for level in range(1, 8)
    for denom in BID_DENOMS
)


def test_bid_steps_exact_values():
    assert bid_steps("2S", "2H") == 1
    assert bid_steps("2S", "3C") == -2
    assert bid_steps("3C", "2S") == 2
    assert bid_steps("2S", "2S") == 0
    assert bid_steps("7NT", "1C") == 34
    assert bid_steps("1C", "7NT") == -34


@pytest.mark.parametrize("invalid_bid", ["Pass", "X", "XX"])
def test_bid_steps_invalid_bids_raise_value_error(invalid_bid):
    with pytest.raises(ValueError):
        bid_steps(invalid_bid, "1C")
    with pytest.raises(ValueError):
        bid_steps("1C", invalid_bid)


def test_bid_steps_antisymmetry_all_valid_bid_pairs():
    assert len(ALL_BIDS) == 35
    for first in ALL_BIDS:
        for second in ALL_BIDS:
            assert bid_steps(first, second) == -bid_steps(second, first)


MATCH_PATTERN_CASES = [
    ("QJ8", "QJx", True),
    ("QJ9", "QJx", False),
    ("AQJ", "QJx", False),
    ("QJ2", "QJ?", True),
    ("QJ9", "QJ?", True),
    ("AQJ", "QJ?", True),
    ("KQJ", "QJ?", True),
    ("K2", "Kx", True),
    ("K8", "Kx", True),
    ("K9", "Kx", False),
    ("KQ", "Kx", False),
    ("AK", "Kx", False),
    ("AK832", "AKxxx", True),
    ("AKT32", "AKxxx", False),
    ("AKQJT", "AK???", True),
    ("AK", "KK", False),
    ("8QJ", "QJx", True),
    ("JQ8", "xQJ", True),
]


@pytest.mark.parametrize("holding, pattern, expected", MATCH_PATTERN_CASES)
def test_match_holding_pattern(holding, pattern, expected):
    assert match_holding_pattern(holding, pattern) == expected


def test_match_holding_pattern_rejects_duplicate_rank_in_holding():
    with pytest.raises(ValueError):
        match_holding_pattern("KK", "KK")


def test_representative_holding():
    assert representative_holding("AKxx") == "AK32"
    assert representative_holding("AKxx", unavailable=["2"]) == "AK43"


def test_expand_unordered_shape_basic_counts():
    expanded = expand_unordered_shape((5, 3, 3, 2))
    assert len(expanded) == 12
    assert sum(1 for shape in expanded if shape[1] == 5) == 3


@pytest.mark.parametrize(
    "shape",
    [
        (5, 3, 3, 2),
        (4, 3, 3, 3),
        (4, 4, 3, 2),
        (7, 2, 2, 2),
        (13, 0, 0, 0),
        (3, 5, 2, 3),
    ],
)
def test_expand_sort_lengths_roundtrip(shape):
    assert shape in expand_unordered_shape(sort_lengths(shape))


@pytest.mark.parametrize(
    "canonical_shape, expected_size",
    [
        ((4, 3, 3, 3), 4),
        ((4, 4, 3, 2), 12),
        ((7, 2, 2, 2), 4),
        ((13, 0, 0, 0), 4),
    ],
)
def test_expand_unordered_shape_canonical_sizes(canonical_shape, expected_size):
    assert (
        len(expand_unordered_shape(sort_lengths(canonical_shape)))
        == expected_size
    )
