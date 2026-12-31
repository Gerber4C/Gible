# Standard Bidding Definitions (`std::`)

**S2 — Standard definitions.** The standalone
[Python registry](../backend/semantics/std_defs.py) currently contains
71 `std::…@1` constants and functions. Use the [S1 expression tree](21_shared_semantics.md#what-runs-today)
to call them on a complete `semantics.Deal`. This registry does not select
bids or change a Partnership Profile. The K–R calculation reuses the existing
engine's suit evaluation. Exact non-integer results use `fractions.Fraction`.

The catalog gives the intended argument domains. The expression checker
does not yet enforce all of them. For example, it accepts malformed rank
literals, while a set literal such as `{H}` has type `Set` and cannot yet be
passed as the `SuitSet` argument of `ControlledSuits`. Use a named suit set
when it describes the intended exclusion.

Every definition in `std::` is:

- fully qualified and immutably versioned (`std::<Name>@1`),
- pure (no `Observer` access, no hidden randomness, no state mutation),
- free of profile-specific bidding cutoffs (partnership thresholds stay in
  `profile::<id>::` or explicit parameters).

---

## 1. Suit sets and basic card queries

| Definition | Signature / Value | Notes |
| --- | --- | --- |
| `std::Majors@1` / `Minors@1` / `AllSuits@1` | `{H,S}` / `{C,D}` / `{C,D,H,S}` | Also `std::RedSuits@1 = {D,H}`, `std::BlackSuits@1 = {C,S}`. |
| `std::OtherMajor@1(s)` / `OtherMinor@1(s)` | `Suit -> Suit` | Requires `s ∈ Majors` or `s ∈ Minors` respectively (static error otherwise). |
| `std::IsMajor@1(s)` / `IsMinor@1(s)` / `SameColor@1(s1,s2)` | `Bool` | Suit predicates. |
| `std::Holding@1(p, s)` / `Len@1(p, s)` / `Has@1(p, s, r)` | `Holding` / `Int[0..13]` / `Bool` | Original deal cards. |
| `std::Top@1(n)` / `Top3@1` / `Top6@1` / `SmallCards@1` | `Set<Rank>` | `Top3 = {A,K,Q}`, `Top6 = {A,K,Q,J,T,9}`, `SmallCards = {2..8}`. |
| `std::TopCount@1(p, s, n)` | `Int[0..n]` | Count of holding cards in `Top(n)`. |
| `std::HasTop3@1(p, s)` | `Bool` | `TopCount(p, s, 3) >= 1` (A, K or Q; J alone is `False`). |
| `std::HasTopN@1(p, s, n, min_count)` | `Bool` | Parameterized helper (`TopCount(p, s, n) >= min_count`). |
| `std::HonorCountAKQJ@1(p, s)` | `Int[0..4]` | Explicitly named to match existing `Hand.honor_count` default without colliding with `Top3`. |
| `std::AceCount@1` / `KingCount@1` / `QueenCount@1` / `JackCount@1` | `(p, excluded_suit: Option<Suit> = Absent) -> Int` | Supports excluding a suit (for example, Voidwood / Exclusion RKCB). |
| `std::KeycardCount@1(p, trump, excluded_suit = Absent)` | `Int[0..5]` | Non-excluded aces plus `trump` K if `trump` is not excluded. Response tables (1430/0314/3041) belong in `profile::`. |
| `std::HasTrumpQueen@1(p, trump)` | `Bool` | `Has(p, trump, Q)`. |

## 2. Shapes and length relations

Reuses S1.1 `ShapeOf`, `UnorderedShapeOf`, `DistributionOf`, `SortLengths`
and `Expand` under `std::`.

- Extremes preserving ties: `std::LongestSuitLen@1(p)`,
  `std::SecondLongestLen@1(p)`, `std::ShortestSuitLen@1(p)`,
  `std::LongestSuits@1(p) -> Set<Suit>` (a 4-4 hand returns both suits).
- Shortness: `std::IsVoid@1(p, s)`, `std::IsSingleton@1(p, s)`,
  `std::IsDoubleton@1(p, s)`, `std::VoidCount@1(p)`,
  `std::SingletonCount@1(p)`, `std::ShortnessCount@1(p)` (`Len <= 1`).
- Balanced families:
  - `std::IsBalanced@1(p)`: `UnorderedShapeOf(p) IN {(4,3,3,3), (4,4,3,2), (5,3,3,2)}` (matches existing `Hand.balanced`).
  - `std::IsBalancedNo5M@1(p)`: `IsBalanced(p) AND Len(p, H) <= 4 AND Len(p, S) <= 4`.
  - `std::IsSemiBalanced@1(p)`: `UnorderedShapeOf(p) IN {(4,3,3,3), (4,4,3,2), (5,3,3,2), (5,4,2,2), (6,3,2,2)}`.

## 3. Points, controls and standard evaluators

| Definition | Formula / basis | Representation |
| --- | --- | --- |
| `std::HCP@1(p)` / `SuitHCP@1(p, s)` | `4A + 3K + 2Q + 1J` | Exact integer (`0..37`). |
| `std::ControlPoints@1(p)` / `SuitControlPoints@1(p, s)` | `2A + 1K` | Exact integer (`0..12`). |
| `std::KRPoints@1(p)` | Kaplan–Rubens (Pavlicek 26-step pure K–R; matches [hand_quality.py](../backend/engine/hand_quality.py)) | Exact rational `n/20`; `mode = "check_only"`. |
| `std::KRDiff@1(p)` | `KRPoints(p) - HCP(p)` | Exact rational `n/20`; does not mutate `HCP`. |
| `std::ZarBasePoints@1(p)` | `HCP + ControlPoints + (L1 + L2 + (L1 - L4))` (matches [zar.py](../backend/engine/zar.py) `conservative`) | Exact integer. Fit-adjusted Zar requires explicit public trump/combined-length arguments. |
| `std::ModernLTC@1(p)` | Sum of per-suit losers capped at 3 per suit, exact half-losers `n/2` | Exact rational `n/2` (`0..12`); see §3.1. |

### 3.1 Modern LTC table (Klinger-style, exact `n/2`)

The naive rule `min(3, len) - count(A, K, Q)` is explicitly rejected because
it misvalues short honors (such as singleton K/Q, KQ doubleton and Qx).
The table below encodes the agreed context-free Modern LTC refinement using
exact half-losers (`n/2`). Trump-suit deductions remain a separate contextual
rule (not mixed in here).

Use the first matching row for the holding's length. The conditions describe
cards present anywhere in that suit. This table uses explicit predicates
so that T and 9 are covered even though neither qualifies for a small-card
`x` in an S1 pattern.

| Length | Condition | Losers (`n/2`) | Note |
| --- | --- | ---: | --- |
| 0 | Void | 0 | |
| 1 | `A` | 0 | |
| 1 | Any non-ace | 1 | Includes singleton K, T and 9. |
| 2 | `AK` | 0 | |
| 2 | `AQ` | 0.5 | Klinger signature adjustment for doubleton `AQ`. |
| 2 | Contains A or K | 1 | Includes KQ. |
| 2 | All remaining doubletons | 2 | |
| 3+ | Contains AKQ | 0 | |
| 3+ | Contains AK or KQ | 1 | Includes KQ9. |
| 3+ | Contains AQ | 1.5 | Owner-confirmed value for AQ without K. |
| 3+ | Contains AJT or KJT | 1.5 | Intermediate-honor upgrade. |
| 3+ | Contains A, K or the pair QJ | 2 | |
| 3+ | Contains Q | 2.5 | Unsupported-queen adjustment. |
| 3+ | All remaining holdings | 3 | Cap at 3 losers per suit. |

## 4. Round controls and controlled suits

Keep all four concepts distinct. By owner decision, **a singleton K counts as
an honor second-round control** even when `include_shortness = false`.

- `std::ShortnessControl@1(p, s)`: `Len = 0 → First`, `Len = 1 → Second`,
  else `None` (pure shortness; ignores A/K).
- `std::FirstRoundControl@1(p, s, include_shortness = true)`:
  `Has(p, s, A) OR (include_shortness AND Len(p, s) == 0)`.
- `std::SecondRoundControl@1(p, s, include_shortness = true)`:
  `Has(p, s, K) OR (include_shortness AND Len(p, s) == 1)` (strictly
  second-round; does not include `A` or void).
- `std::HasControl@1(p, s, include_shortness = true)`:
  `FirstRoundControl OR SecondRoundControl` (first- or second-round control).
- `std::ControlledSuits@1(p, excluded_suits = {}, include_shortness = true) -> Set<Suit>`:
  suits outside `excluded_suits` satisfying `HasControl`.

## 5. Stopper ladder (`StopperLevel`, `Has*`, `Can*`)

Follows Richard Pavlicek's published `rpbridge.net/8j17.htm` Guards standard
(same author as Gible's K–R implementation), capped at double stoppers (`2`).
Triple stoppers are intentionally omitted.

Define `std::StopperLevel@1(p, s) -> Exact` returning the highest satisfied
value in `{0, 0.5, 1, 2}` (stored as `n/2`):

| Cumulative predicate | Condition | Base examples (and any dominating holding) |
| --- | --- | --- |
| `std::CanSemiStop@1(p, s)` (`>= 0.5`) | `Len >= 5` OR `∃ r ∈ {1..4}: TopCount(r+1) >= 1 AND Len >= r` | `K`, `Q?`, `J??`, `T???`, any 5+ |
| `std::CanSingleStop@1(p, s)` (`>= 1`) | `Len >= 6` OR `∃ r ∈ {1..5}: TopCount(r) >= 1 AND Len >= r` | `A`, `K?`, `Q??`, `J???`, `T????`, any 6+ |
| `std::CanDoubleStop@1(p, s)` (`>= 2`) | `∃ r ∈ {1..4}: TopCount(r) >= 1 AND TopCount(r+2) >= 2 AND Len >= r+1` | `AK`, `AQ`, `AJ?`, `KJ?`, `QT??`, `J9???` |

Monotonicity: `CanDoubleStop ⇒ CanSingleStop ⇒ CanSemiStop` holds for every
possible holding.

Strict (mutually exclusive) tier predicates:

- `std::HasSemiStopper@1(p, s)` = `CanSemiStop(p, s) AND NOT CanSingleStop(p, s)`
- `std::HasSingleStopper@1(p, s)` = `CanSingleStop(p, s) AND NOT CanDoubleStop(p, s)`
- `std::HasDoubleStopper@1(p, s)` = `CanDoubleStop(p, s)` (alias, since the
  ladder stops at `2`)

## 6. Partnership and fit primitives

- `std::CombinedLen@1(side, s)` = `Len(p1, s) + Len(p2, s)`
- `std::CombinedHCP@1(side)` = `HCP(p1) + HCP(p2)`
- `std::CombinedControlPoints@1(side)` = `ControlPoints(p1) + ControlPoints(p2)`
- `std::CombinedKRPoints@1(side)` = `KRPoints(p1) + KRPoints(p2)`
- `std::HasFit@1(side, s, min_len = 8)` = `CombinedLen(side, s) >= min_len`
- `std::FitPattern@1(side, s)` = `(Len(p1, s), Len(p2, s))` (preserves 4-4 vs
  5-3 vs 6-2).

## 7. Explicitly excluded from `std::` (kept in `profile::`)

These concepts vary by system or partnership and must not be placed in `std::`:

- Good suit (好套), hard/soft values (硬点/软点), wasted values (废点/无废点)
- Minimum / non-minimum / maximum (低限/非低限/高限), absolute maximum (16/15)
- Daqiush-specific helpers: `daqiush_qj_discount_v1`,
  `shapely_control_points`, `shapely_description_proxy`, and the
  five-card-major inquiry-specific `inquiry_stopper` in
  [hand_quality.py](../backend/engine/hand_quality.py)
- Opening ranges, weak twos, forcing agreements, cue rules and keycard
  response tables (1430 / 0314 / 3041)
