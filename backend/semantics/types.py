"""S1.1 core bridge types, ranks, holding patterns, shapes and bid steps."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from itertools import permutations
from typing import Iterable, Sequence


class Seat(str, Enum):
    N = "N"
    E = "E"
    S = "S"
    W = "W"


class Side(str, Enum):
    NS = "NS"
    EW = "EW"


class Suit(str, Enum):
    S = "S"
    H = "H"
    D = "D"
    C = "C"


class Denom(str, Enum):
    C = "C"
    D = "D"
    H = "H"
    S = "S"
    NT = "NT"


class Origin(str, Enum):
    DELIBERATE = "Deliberate"
    NO_MEANING = "NoMeaning"
    UNKNOWN_MEANING = "UnknownMeaning"


class Verdict(str, Enum):
    TRUE = "True"
    FALSE = "False"
    UNKNOWN = "Unknown"
    CONFLICT = "Conflict"


class DiagnosticCode(str, Enum):
    INVALID_EXPRESSION = "InvalidExpression"
    MISSING_DEFINITION = "MissingDefinition"
    AMBIGUOUS_REF = "AmbiguousRef"
    MISSING_MEANING = "MissingMeaning"
    SOLVER_INCONCLUSIVE = "SolverInconclusive"
    PARTIAL_PRIORITY_NEGATION = "partial_priority_negation"
    NO_PRIORITY_NEGATION = "no_priority_negation"


SEAT_ORDER: tuple[Seat, ...] = (Seat.N, Seat.E, Seat.S, Seat.W)
SUIT_ORDER: tuple[Suit, ...] = (Suit.S, Suit.H, Suit.D, Suit.C)
DENOM_ORDER: tuple[Denom, ...] = (Denom.C, Denom.D, Denom.H, Denom.S, Denom.NT)
RANK_ORDER: tuple[str, ...] = tuple("AKQJT98765432")
Rank = str

ALL_RANKS: frozenset[str] = frozenset(RANK_ORDER)
ALL_SUITS: frozenset[Suit] = frozenset(SUIT_ORDER)
MAJORS: frozenset[Suit] = frozenset((Suit.H, Suit.S))
MINORS: frozenset[Suit] = frozenset((Suit.C, Suit.D))
RED_SUITS: frozenset[Suit] = frozenset((Suit.D, Suit.H))
BLACK_SUITS: frozenset[Suit] = frozenset((Suit.C, Suit.S))


def top_ranks(n: int) -> frozenset[str]:
    """Return the n highest ranks in AKQJT98765432 for 0 <= n <= 13."""
    if isinstance(n, bool) or not isinstance(n, int) or not (0 <= n <= 13):
        raise ValueError(f"Top(n) requires integer 0 <= n <= 13, got {n!r}")
    return frozenset(RANK_ORDER[:n])


TOP3: frozenset[str] = top_ranks(3)
TOP6: frozenset[str] = top_ranks(6)
SMALL_CARDS: frozenset[str] = ALL_RANKS - TOP6  # {2,3,4,5,6,7,8}
SMALL_CARD_ASC: tuple[str, ...] = tuple("2345678")
ALL_RANK_ASC: tuple[str, ...] = tuple("23456789TJQKA")

Shape = tuple[int, int, int, int]  # (S, H, D, C)
UnorderedShape = tuple[int, int, int, int]  # descending
Distribution = tuple[int, int, int, int]  # (N, E, S, W)


def side_of(seat: Seat) -> Side:
    return Side.NS if seat in (Seat.N, Seat.S) else Side.EW


def seats_of_side(side: Side) -> tuple[Seat, Seat]:
    return (Seat.N, Seat.S) if side is Side.NS else (Seat.E, Seat.W)


def relative_seat(anchor: Seat, relation: str) -> Seat:
    idx = SEAT_ORDER.index(anchor)
    offsets = {"LHO": 1, "PartnerOf": 2, "RHO": 3}
    if relation not in offsets:
        raise ValueError(f"Unknown seat relation: {relation!r}")
    return SEAT_ORDER[(idx + offsets[relation]) % 4]


def other_major(suit: Suit) -> Suit:
    if suit is Suit.H:
        return Suit.S
    if suit is Suit.S:
        return Suit.H
    raise ValueError(f"OtherMajor requires a major suit, got {suit!r}")


def other_minor(suit: Suit) -> Suit:
    if suit is Suit.C:
        return Suit.D
    if suit is Suit.D:
        return Suit.C
    raise ValueError(f"OtherMinor requires a minor suit, got {suit!r}")


def canonical_holding(ranks: Iterable[str]) -> str:
    seen: set[str] = set()
    for ch in ranks:
        r = str(ch).upper()
        if r not in ALL_RANKS:
            raise ValueError(f"Invalid rank: {ch!r}")
        if r in seen:
            raise ValueError(f"Duplicate rank in holding: {r}")
        seen.add(r)
    return "".join(r for r in RANK_ORDER if r in seen)


@dataclass(frozen=True)
class Call:
    kind: str  # "Pass", "X", "XX", "Bid"
    level: int | None = None
    denom: Denom | None = None

    def __post_init__(self) -> None:
        if self.kind in ("Pass", "X", "XX"):
            if self.level is not None or self.denom is not None:
                raise ValueError(f"{self.kind} cannot have level or denom")
        elif self.kind == "Bid":
            if (
                isinstance(self.level, bool)
                or not isinstance(self.level, int)
                or not (1 <= self.level <= 7)
                or not isinstance(self.denom, Denom)
            ):
                raise ValueError(f"Invalid contract bid: level={self.level!r}, denom={self.denom!r}")
        else:
            raise ValueError(f"Unknown call kind: {self.kind!r}")

    @property
    def is_bid(self) -> bool:
        return self.kind == "Bid"

    def __str__(self) -> str:
        if self.kind != "Bid":
            return self.kind
        return f"{self.level}{self.denom.value}"


PASS_CALL = Call("Pass")
DOUBLE_CALL = Call("X")
REDOUBLE_CALL = Call("XX")


def parse_call(text: str | Call) -> Call:
    if isinstance(text, Call):
        return text
    raw = str(text).strip()
    upper = raw.upper()
    if upper in ("P", "PASS"):
        return PASS_CALL
    if upper in ("X", "DBL", "DOUBLE"):
        return DOUBLE_CALL
    if upper in ("XX", "RDBL", "REDOUBLE"):
        return REDOUBLE_CALL
    if len(upper) in (2, 3) and upper[0].isdigit():
        level = int(upper[0])
        d_str = upper[1:]
        if d_str == "N":
            d_str = "NT"
        try:
            denom = Denom(d_str)
        except ValueError as exc:
            raise ValueError(f"Invalid denomination in call: {raw!r}") from exc
        return Call("Bid", level=level, denom=denom)
    raise ValueError(f"Cannot parse call: {raw!r}")


def bid_rank(call: Call) -> int:
    """Rank 0..34 for 1C..7NT. Raises ValueError for Pass, X, XX."""
    if not call.is_bid or call.level is None or call.denom is None:
        raise ValueError(f"Non-bid call has no bid rank: {call}")
    return (call.level - 1) * 5 + DENOM_ORDER.index(call.denom)


def bid_steps(a: Call | str, b: Call | str) -> int:
    """Signed integer BidRank(a) - BidRank(b) in [-34, +34]."""
    ca = parse_call(a)
    cb = parse_call(b)
    return bid_rank(ca) - bid_rank(cb)


def is_legal_call(prefix: Sequence[tuple[Seat, Call]], seat: Seat, call: Call) -> tuple[bool, str]:
    """Validate whether (seat, call) is legal after prefix (ignoring turn order if empty)."""
    last_bid: Call | None = None
    last_bid_side: Side | None = None
    last_non_pass: tuple[Side, Call] | None = None
    trailing_passes = 0
    for s, c in prefix:
        if c.is_bid:
            last_bid = c
            last_bid_side = side_of(s)
            last_non_pass = (last_bid_side, c)
            trailing_passes = 0
        elif c.kind == "Pass":
            trailing_passes += 1
        else:
            last_non_pass = (side_of(s), c)
            trailing_passes = 0
    if last_bid is not None and trailing_passes >= 3:
        return False, "Auction already ended after three consecutive passes"
    if last_bid is None and trailing_passes >= 4:
        return False, "Auction already passed out"

    actor_side = side_of(seat)
    if call.kind == "Pass":
        return True, ""
    if call.is_bid:
        if last_bid is not None and bid_steps(call, last_bid) <= 0:
            return False, f"Bid {call} is not higher than {last_bid}"
        return True, ""
    if call.kind == "X":
        if last_non_pass is None or not last_non_pass[1].is_bid:
            return False, "Double requires the last non-pass call to be a contract bid"
        if last_non_pass[0] is actor_side:
            return False, "Cannot double partner's bid"
        return True, ""
    if call.kind == "XX":
        if last_non_pass is None or last_non_pass[1].kind != "X":
            return False, "Redouble requires the last non-pass call to be a double"
        if last_non_pass[0] is actor_side:
            return False, "Cannot redouble partner's double"
        return True, ""
    return False, f"Unknown call: {call}"


@dataclass(frozen=True)
class Deal:
    """Complete deal partitioning all 52 distinct cards across N, E, S, W."""

    hands: dict[Seat, dict[Suit, str]]

    def __post_init__(self) -> None:
        normalized: dict[Seat, dict[Suit, str]] = {}
        seen: set[tuple[Suit, str]] = set()
        for seat in SEAT_ORDER:
            if seat not in self.hands:
                raise ValueError(f"Missing seat {seat.value} in deal")
            raw_hand = self.hands[seat]
            suit_map: dict[Suit, str] = {}
            total = 0
            for suit in SUIT_ORDER:
                holding = canonical_holding(raw_hand.get(suit, ""))
                for r in holding:
                    card = (suit, r)
                    if card in seen:
                        raise ValueError(f"Duplicate card {suit.value}{r} in deal")
                    seen.add(card)
                suit_map[suit] = holding
                total += len(holding)
            if total != 13:
                raise ValueError(f"Seat {seat.value} must have 13 cards, got {total}")
            normalized[seat] = suit_map
        if len(seen) != 52:
            raise ValueError(f"Deal must contain 52 unique cards, got {len(seen)}")
        object.__setattr__(self, "hands", normalized)

    def holding(self, seat: Seat, suit: Suit) -> str:
        return self.hands[seat][suit]

    def has(self, seat: Seat, suit: Suit, rank: str) -> bool:
        return rank.upper() in self.hands[seat][suit]

    def length(self, seat: Seat, suit: Suit) -> int:
        return len(self.hands[seat][suit])

    @classmethod
    def from_compact(cls, hands: dict[str, dict[str, str]]) -> "Deal":
        converted: dict[Seat, dict[Suit, str]] = {}
        for sk, smap in hands.items():
            seat = Seat(sk.upper())
            converted[seat] = {Suit(k.upper()): v.replace("10", "T").replace("-", "") for k, v in smap.items()}
        return cls(converted)


def shape_of(deal: Deal, seat: Seat) -> Shape:
    return tuple(deal.length(seat, s) for s in SUIT_ORDER)  # type: ignore[return-value]


def sort_lengths(shape: Shape) -> UnorderedShape:
    if len(shape) != 4 or sum(shape) != 13 or any(x < 0 for x in shape):
        raise ValueError(f"Invalid shape: {shape!r}")
    return tuple(sorted(shape, reverse=True))  # type: ignore[return-value]


def unordered_shape_of(deal: Deal, seat: Seat) -> UnorderedShape:
    return sort_lengths(shape_of(deal, seat))


def distribution_of(deal: Deal, suit: Suit) -> Distribution:
    return tuple(deal.length(seat, suit) for seat in SEAT_ORDER)  # type: ignore[return-value]


def expand_unordered_shape(u: UnorderedShape) -> frozenset[Shape]:
    """Return all distinct ordered shapes (S,H,D,C) sorting to u."""
    canonical = sort_lengths(u)
    return frozenset(permutations(canonical))  # type: ignore[arg-type]


def _parse_pattern_slots(pattern: str) -> list[str]:
    text = pattern.strip().replace("10", "T")
    if text in ("", "-"):
        return []
    slots: list[str] = []
    for ch in text:
        if ch == "x":
            slots.append("x")
        elif ch == "?":
            slots.append("?")
        else:
            r = ch.upper()
            if r not in ALL_RANKS:
                raise ValueError(f"Invalid pattern symbol: {ch!r}")
            slots.append(r)
    return slots


def match_holding_pattern(holding: str, pattern: str) -> bool:
    """Match a complete holding against literal ranks, x ({2..8}), and ? (any rank).

    Order-independent; each slot consumes one distinct card.
    """
    actual = set(canonical_holding(holding))
    slots = _parse_pattern_slots(pattern)
    if len(actual) != len(slots):
        return False
    literals: set[str] = set()
    x_count = 0
    q_count = 0
    for slot in slots:
        if slot == "x":
            x_count += 1
        elif slot == "?":
            q_count += 1
        else:
            if slot in literals:
                return False  # duplicate literal rank in pattern is impossible
            literals.add(slot)
    if not literals.issubset(actual):
        return False
    remaining = actual - literals
    small_remaining = remaining & SMALL_CARDS
    if len(small_remaining) < x_count:
        return False
    return len(remaining) == x_count + q_count


def representative_holding(pattern: str, unavailable: Iterable[str] = ()) -> str:
    """Construct a display example, picking lowest available small cards first.

    Display convention only; never use as evidence or training distribution.
    """
    slots = _parse_pattern_slots(pattern)
    blocked = {str(r).upper() for r in unavailable}
    used: set[str] = set()
    x_count = 0
    q_count = 0
    for slot in slots:
        if slot == "x":
            x_count += 1
        elif slot == "?":
            q_count += 1
        else:
            if slot in blocked or slot in used:
                raise ValueError(f"Literal rank {slot} unavailable or duplicated")
            used.add(slot)
    for _ in range(x_count):
        chosen = next((r for r in SMALL_CARD_ASC if r not in blocked and r not in used), None)
        if chosen is None:
            raise ValueError(f"No small card available for pattern {pattern!r}")
        used.add(chosen)
    for _ in range(q_count):
        chosen = next((r for r in ALL_RANK_ASC if r not in blocked and r not in used), None)
        if chosen is None:
            raise ValueError(f"No rank available for pattern {pattern!r}")
        used.add(chosen)
    return canonical_holding(used)


def is_passed_hand(
    events: Sequence[tuple[Seat, Call, Origin]],
    seat: Seat,
    before_pos: int | None = None,
) -> bool:
    """True iff seat made a classical Deliberate OpenPass in the observed prefix.

    NoMeaning (e.g. simulator auto-pass) and UnknownMeaning never establish this.
    """
    limit = len(events) if before_pos is None else before_pos
    opened = False
    for idx in range(limit):
        s, c, origin = events[idx]
        if s is seat and c.kind == "Pass" and not opened and origin is Origin.DELIBERATE:
            return True
        if c.is_bid:
            opened = True
    return False
