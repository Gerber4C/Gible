"""S2 standard definitions catalog (std::*@1) with exact arithmetic."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Callable

from engine.hand_quality import _kr_suit

from .types import (
    ALL_SUITS,
    BLACK_SUITS,
    MAJORS,
    MINORS,
    RED_SUITS,
    SMALL_CARDS,
    SUIT_ORDER,
    TOP3,
    TOP6,
    Deal,
    Rank,
    Seat,
    Side,
    Suit,
    UnorderedShape,
    distribution_of,
    expand_unordered_shape,
    other_major,
    other_minor,
    seats_of_side,
    shape_of,
    sort_lengths,
    top_ranks,
    unordered_shape_of,
)

BALANCED_SHAPES: frozenset[UnorderedShape] = frozenset(
    ((4, 3, 3, 3), (4, 4, 3, 2), (5, 3, 3, 2))
)
SEMI_BALANCED_SHAPES: frozenset[UnorderedShape] = frozenset(
    ((4, 3, 3, 3), (4, 4, 3, 2), (5, 3, 3, 2), (5, 4, 2, 2), (6, 3, 2, 2))
)
HCP_POINTS: dict[str, int] = {"A": 4, "K": 3, "Q": 2, "J": 1}


@dataclass(frozen=True)
class Definition:
    ref: str
    params: tuple[str, ...]  # type names: Seat, Side, Suit, Rank, Int, OptSuit, SuitSet, Shape, UnorderedShape
    return_type: str
    fn: Callable[..., Any]
    mode: str = "pure"  # "pure" | "check_only"
    is_constant: bool = False


def _holding_len(holding: str) -> int:
    return len(holding)


def _top_count_holding(holding: str, n: int) -> int:
    t = top_ranks(n)
    return sum(1 for r in holding if r in t)


def suit_modern_ltc(holding: str) -> Fraction:
    """Agreed Klinger-style Modern LTC for one suit, exact half-losers (n/2).

    Singleton K = 1; AQ... (3+ cards without K) = 1.5; capped at 3 losers.
    """
    n = len(holding)
    cards = set(holding)
    has_a = "A" in cards
    has_k = "K" in cards
    has_q = "Q" in cards
    has_j = "J" in cards
    has_t = "T" in cards

    if n == 0:
        return Fraction(0, 1)
    if n == 1:
        return Fraction(0, 1) if has_a else Fraction(1, 1)
    if n == 2:
        if has_a and has_k:
            return Fraction(0, 1)
        if has_a and has_q:
            return Fraction(1, 2)
        if (has_k and has_q) or has_a or has_k:
            return Fraction(1, 1)
        return Fraction(2, 1)

    # n >= 3
    if has_a and has_k and has_q:
        return Fraction(0, 1)
    if (has_a and has_k) or (has_k and has_q):
        return Fraction(1, 1)
    if has_a and has_q:
        return Fraction(3, 2)
    if (has_a and has_j and has_t) or (has_k and has_j and has_t):
        return Fraction(3, 2)
    if has_a or has_k or (has_q and has_j):
        return Fraction(2, 1)
    if has_q:
        return Fraction(5, 2)
    return Fraction(3, 1)


def stopper_level_holding(holding: str) -> Fraction:
    """Pavlicek Guards ladder capped at 2: returns Fraction in {0, 1/2, 1, 2}."""
    n = len(holding)
    if any(_top_count_holding(holding, r) >= 1 and _top_count_holding(holding, r + 2) >= 2 and n >= r + 1 for r in (1, 2, 3, 4)):
        return Fraction(2, 1)
    if n >= 6 or any(_top_count_holding(holding, r) >= 1 and n >= r for r in (1, 2, 3, 4, 5)):
        return Fraction(1, 1)
    if n >= 5 or any(_top_count_holding(holding, r + 1) >= 1 and n >= r for r in (1, 2, 3, 4)):
        return Fraction(1, 2)
    return Fraction(0, 1)


def _suit_hcp(holding: str) -> int:
    return sum(HCP_POINTS.get(r, 0) for r in holding)


def _suit_controls(holding: str) -> int:
    return (2 if "A" in holding else 0) + (1 if "K" in holding else 0)


def _kr_twentieths(deal: Deal, seat: Seat) -> int:
    total = sum(_kr_suit(deal.holding(seat, s))["twentieths"] for s in SUIT_ORDER)
    balanced_4333 = unordered_shape_of(deal, seat) == (4, 3, 3, 3)
    return total - 20 + (10 if balanced_4333 else 0)


def _ace_count(deal: Deal, seat: Seat, excluded: Suit | None = None) -> int:
    return sum(1 for s in SUIT_ORDER if s != excluded and deal.has(seat, s, "A"))


def _king_count(deal: Deal, seat: Seat, excluded: Suit | None = None) -> int:
    return sum(1 for s in SUIT_ORDER if s != excluded and deal.has(seat, s, "K"))


def _queen_count(deal: Deal, seat: Seat, excluded: Suit | None = None) -> int:
    return sum(1 for s in SUIT_ORDER if s != excluded and deal.has(seat, s, "Q"))


def _jack_count(deal: Deal, seat: Seat, excluded: Suit | None = None) -> int:
    return sum(1 for s in SUIT_ORDER if s != excluded and deal.has(seat, s, "J"))


def _keycard_count(deal: Deal, seat: Seat, trump: Suit, excluded: Suit | None = None) -> int:
    aces = _ace_count(deal, seat, excluded)
    trump_k = 1 if (trump != excluded and deal.has(seat, trump, "K")) else 0
    return aces + trump_k


def _first_round_control(deal: Deal, seat: Seat, suit: Suit, include_shortness: bool = True) -> bool:
    return deal.has(seat, suit, "A") or (include_shortness and deal.length(seat, suit) == 0)


def _second_round_control(deal: Deal, seat: Seat, suit: Suit, include_shortness: bool = True) -> bool:
    # Owner-confirmed: singleton K counts as an honor second-round control.
    return deal.has(seat, suit, "K") or (include_shortness and deal.length(seat, suit) == 1)


def _shortness_control(deal: Deal, seat: Seat, suit: Suit) -> str:
    n = deal.length(seat, suit)
    if n == 0:
        return "First"
    if n == 1:
        return "Second"
    return "None"


def _has_control(deal: Deal, seat: Seat, suit: Suit, include_shortness: bool = True) -> bool:
    return _first_round_control(deal, seat, suit, include_shortness) or _second_round_control(
        deal, seat, suit, include_shortness
    )


def _controlled_suits(
    deal: Deal, seat: Seat, excluded_suits: frozenset[Suit] = frozenset(), include_shortness: bool = True
) -> frozenset[Suit]:
    return frozenset(s for s in SUIT_ORDER if s not in excluded_suits and _has_control(deal, seat, s, include_shortness))


def _zar_base(deal: Deal, seat: Seat) -> int:
    hcp = sum(_suit_hcp(deal.holding(seat, s)) for s in SUIT_ORDER)
    controls = sum(_suit_controls(deal.holding(seat, s)) for s in SUIT_ORDER)
    l1, l2, _, l4 = unordered_shape_of(deal, seat)
    return hcp + controls + (l1 + l2 + l1 - l4)


def _build_std_registry() -> dict[str, Definition]:
    defs: list[Definition] = [
        # Constants
        Definition("std::Majors@1", (), "SuitSet", lambda _d: MAJORS, is_constant=True),
        Definition("std::Minors@1", (), "SuitSet", lambda _d: MINORS, is_constant=True),
        Definition("std::AllSuits@1", (), "SuitSet", lambda _d: ALL_SUITS, is_constant=True),
        Definition("std::RedSuits@1", (), "SuitSet", lambda _d: RED_SUITS, is_constant=True),
        Definition("std::BlackSuits@1", (), "SuitSet", lambda _d: BLACK_SUITS, is_constant=True),
        Definition("std::Top3@1", (), "RankSet", lambda _d: TOP3, is_constant=True),
        Definition("std::Top6@1", (), "RankSet", lambda _d: TOP6, is_constant=True),
        Definition("std::SmallCards@1", (), "RankSet", lambda _d: SMALL_CARDS, is_constant=True),
        # Suit relations
        Definition("std::OtherMajor@1", ("Major",), "Suit", lambda _d, s: other_major(s)),
        Definition("std::OtherMinor@1", ("Minor",), "Suit", lambda _d, s: other_minor(s)),
        Definition("std::IsMajor@1", ("Suit",), "Bool", lambda _d, s: s in MAJORS),
        Definition("std::IsMinor@1", ("Suit",), "Bool", lambda _d, s: s in MINORS),
        Definition(
            "std::SameColor@1",
            ("Suit", "Suit"),
            "Bool",
            lambda _d, s1, s2: (s1 in RED_SUITS) == (s2 in RED_SUITS),
        ),
        # Holdings and counts
        Definition("std::Top@1", ("Int",), "RankSet", lambda _d, n: top_ranks(n)),
        Definition("std::Holding@1", ("Seat", "Suit"), "Holding", lambda d, p, s: d.holding(p, s)),
        Definition("std::Len@1", ("Seat", "Suit"), "Int", lambda d, p, s: d.length(p, s)),
        Definition("std::Has@1", ("Seat", "Suit", "Rank"), "Bool", lambda d, p, s, r: d.has(p, s, r)),
        Definition(
            "std::TopCount@1",
            ("Seat", "Suit", "Int"),
            "Int",
            lambda d, p, s, n: _top_count_holding(d.holding(p, s), n),
        ),
        Definition(
            "std::HasTop3@1",
            ("Seat", "Suit"),
            "Bool",
            lambda d, p, s: _top_count_holding(d.holding(p, s), 3) >= 1,
        ),
        Definition(
            "std::HasTopN@1",
            ("Seat", "Suit", "Int", "Int"),
            "Bool",
            lambda d, p, s, n, min_count: _top_count_holding(d.holding(p, s), n) >= min_count,
        ),
        Definition(
            "std::HonorCountAKQJ@1",
            ("Seat", "Suit"),
            "Int",
            lambda d, p, s: _top_count_holding(d.holding(p, s), 4),
        ),
        Definition("std::AceCount@1", ("Seat", "OptSuit?"), "Int", _ace_count),
        Definition("std::KingCount@1", ("Seat", "OptSuit?"), "Int", _king_count),
        Definition("std::QueenCount@1", ("Seat", "OptSuit?"), "Int", _queen_count),
        Definition("std::JackCount@1", ("Seat", "OptSuit?"), "Int", _jack_count),
        Definition("std::KeycardCount@1", ("Seat", "Suit", "OptSuit?"), "Int", _keycard_count),
        Definition(
            "std::HasTrumpQueen@1",
            ("Seat", "Suit"),
            "Bool",
            lambda d, p, trump: d.has(p, trump, "Q"),
        ),
        # Shapes and lengths
        Definition("std::ShapeOf@1", ("Seat",), "Shape", shape_of),
        Definition("std::UnorderedShapeOf@1", ("Seat",), "UnorderedShape", unordered_shape_of),
        Definition("std::DistributionOf@1", ("Suit",), "Distribution", distribution_of),
        Definition("std::SortLengths@1", ("Shape",), "UnorderedShape", lambda _d, sh: sort_lengths(sh)),
        Definition("std::Expand@1", ("UnorderedShape",), "ShapeSet", lambda _d, u: expand_unordered_shape(u)),
        Definition("std::LongestSuitLen@1", ("Seat",), "Int", lambda d, p: unordered_shape_of(d, p)[0]),
        Definition("std::SecondLongestLen@1", ("Seat",), "Int", lambda d, p: unordered_shape_of(d, p)[1]),
        Definition("std::ShortestSuitLen@1", ("Seat",), "Int", lambda d, p: unordered_shape_of(d, p)[3]),
        Definition(
            "std::LongestSuits@1",
            ("Seat",),
            "SuitSet",
            lambda d, p: frozenset(
                s for s in SUIT_ORDER if d.length(p, s) == unordered_shape_of(d, p)[0]
            ),
        ),
        Definition("std::IsVoid@1", ("Seat", "Suit"), "Bool", lambda d, p, s: d.length(p, s) == 0),
        Definition("std::IsSingleton@1", ("Seat", "Suit"), "Bool", lambda d, p, s: d.length(p, s) == 1),
        Definition("std::IsDoubleton@1", ("Seat", "Suit"), "Bool", lambda d, p, s: d.length(p, s) == 2),
        Definition("std::VoidCount@1", ("Seat",), "Int", lambda d, p: sum(1 for s in SUIT_ORDER if d.length(p, s) == 0)),
        Definition(
            "std::SingletonCount@1",
            ("Seat",),
            "Int",
            lambda d, p: sum(1 for s in SUIT_ORDER if d.length(p, s) == 1),
        ),
        Definition(
            "std::ShortnessCount@1",
            ("Seat",),
            "Int",
            lambda d, p: sum(1 for s in SUIT_ORDER if d.length(p, s) <= 1),
        ),
        Definition(
            "std::IsBalanced@1",
            ("Seat",),
            "Bool",
            lambda d, p: unordered_shape_of(d, p) in BALANCED_SHAPES,
        ),
        Definition(
            "std::IsBalancedNo5M@1",
            ("Seat",),
            "Bool",
            lambda d, p: unordered_shape_of(d, p) in BALANCED_SHAPES
            and d.length(p, Suit.H) <= 4
            and d.length(p, Suit.S) <= 4,
        ),
        Definition(
            "std::IsSemiBalanced@1",
            ("Seat",),
            "Bool",
            lambda d, p: unordered_shape_of(d, p) in SEMI_BALANCED_SHAPES,
        ),
        # Points and evaluators
        Definition(
            "std::HCP@1",
            ("Seat",),
            "Int",
            lambda d, p: sum(_suit_hcp(d.holding(p, s)) for s in SUIT_ORDER),
        ),
        Definition("std::SuitHCP@1", ("Seat", "Suit"), "Int", lambda d, p, s: _suit_hcp(d.holding(p, s))),
        Definition(
            "std::ControlPoints@1",
            ("Seat",),
            "Int",
            lambda d, p: sum(_suit_controls(d.holding(p, s)) for s in SUIT_ORDER),
        ),
        Definition(
            "std::SuitControlPoints@1",
            ("Seat", "Suit"),
            "Int",
            lambda d, p, s: _suit_controls(d.holding(p, s)),
        ),
        Definition(
            "std::KRPoints@1",
            ("Seat",),
            "Exact",
            lambda d, p: Fraction(_kr_twentieths(d, p), 20),
            mode="check_only",
        ),
        Definition(
            "std::KRDiff@1",
            ("Seat",),
            "Exact",
            lambda d, p: Fraction(_kr_twentieths(d, p), 20)
            - sum(_suit_hcp(d.holding(p, s)) for s in SUIT_ORDER),
            mode="check_only",
        ),
        Definition("std::ZarBasePoints@1", ("Seat",), "Int", _zar_base),
        Definition(
            "std::ModernLTC@1",
            ("Seat",),
            "Exact",
            lambda d, p: sum((suit_modern_ltc(d.holding(p, s)) for s in SUIT_ORDER), Fraction(0, 1)),
        ),
        # Round controls
        Definition("std::ShortnessControl@1", ("Seat", "Suit"), "Text", _shortness_control),
        Definition("std::FirstRoundControl@1", ("Seat", "Suit", "Bool?"), "Bool", _first_round_control),
        Definition("std::SecondRoundControl@1", ("Seat", "Suit", "Bool?"), "Bool", _second_round_control),
        Definition("std::HasControl@1", ("Seat", "Suit", "Bool?"), "Bool", _has_control),
        Definition("std::ControlledSuits@1", ("Seat", "SuitSet?", "Bool?"), "SuitSet", _controlled_suits),
        # Stopper ladder (capped at 2)
        Definition(
            "std::StopperLevel@1",
            ("Seat", "Suit"),
            "Exact",
            lambda d, p, s: stopper_level_holding(d.holding(p, s)),
        ),
        Definition(
            "std::CanSemiStop@1",
            ("Seat", "Suit"),
            "Bool",
            lambda d, p, s: stopper_level_holding(d.holding(p, s)) >= Fraction(1, 2),
        ),
        Definition(
            "std::CanSingleStop@1",
            ("Seat", "Suit"),
            "Bool",
            lambda d, p, s: stopper_level_holding(d.holding(p, s)) >= Fraction(1, 1),
        ),
        Definition(
            "std::CanDoubleStop@1",
            ("Seat", "Suit"),
            "Bool",
            lambda d, p, s: stopper_level_holding(d.holding(p, s)) >= Fraction(2, 1),
        ),
        Definition(
            "std::HasSemiStopper@1",
            ("Seat", "Suit"),
            "Bool",
            lambda d, p, s: stopper_level_holding(d.holding(p, s)) == Fraction(1, 2),
        ),
        Definition(
            "std::HasSingleStopper@1",
            ("Seat", "Suit"),
            "Bool",
            lambda d, p, s: stopper_level_holding(d.holding(p, s)) == Fraction(1, 1),
        ),
        Definition(
            "std::HasDoubleStopper@1",
            ("Seat", "Suit"),
            "Bool",
            lambda d, p, s: stopper_level_holding(d.holding(p, s)) >= Fraction(2, 1),
        ),
        # Partnership / fit primitives
        Definition(
            "std::CombinedLen@1",
            ("Side", "Suit"),
            "Int",
            lambda d, side, s: sum(d.length(p, s) for p in seats_of_side(side)),
        ),
        Definition(
            "std::CombinedHCP@1",
            ("Side",),
            "Int",
            lambda d, side: sum(
                _suit_hcp(d.holding(p, s)) for p in seats_of_side(side) for s in SUIT_ORDER
            ),
        ),
        Definition(
            "std::CombinedControlPoints@1",
            ("Side",),
            "Int",
            lambda d, side: sum(
                _suit_controls(d.holding(p, s)) for p in seats_of_side(side) for s in SUIT_ORDER
            ),
        ),
        Definition(
            "std::CombinedKRPoints@1",
            ("Side",),
            "Exact",
            lambda d, side: Fraction(sum(_kr_twentieths(d, p) for p in seats_of_side(side)), 20),
            mode="check_only",
        ),
        Definition(
            "std::HasFit@1",
            ("Side", "Suit", "Int?"),
            "Bool",
            lambda d, side, s, min_len=8: sum(d.length(p, s) for p in seats_of_side(side)) >= min_len,
        ),
        Definition(
            "std::FitPattern@1",
            ("Side", "Suit"),
            "Tuple",
            lambda d, side, s: tuple(d.length(p, s) for p in seats_of_side(side)),
        ),
    ]
    return {d.ref: d for d in defs}


STD_DEFINITIONS: dict[str, Definition] = _build_std_registry()
