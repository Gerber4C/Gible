# Shared Bidding Semantics

**S1.1–S1.4 — Expression language.** The design below is the target for
[S1](08_roadmap_todo.md#agreed-development-stages). The standalone kernel
implements a subset. Mathematical examples describe the intended meaning.
See the [executable JSON example](23_public_call_meanings.md#running-the-example)
for the current object format.

## What runs today

The offline package [backend/semantics](../backend/semantics/__init__.py)
is separate from the bidding runtime. From `backend`, import `semantics`.

| Entry point | Current scope |
| --- | --- |
| [Bridge values](../backend/semantics/types.py) | `Deal.from_compact` takes a mapping of N/E/S/W to suit holdings and checks the full 52-card partition. Shapes, patterns, bid steps and `is_passed_hand` are available as Python helpers. |
| [Expressions](../backend/semantics/ast.py) | `check_expr` checks a JSON-shaped expression tree for selected type, scope and reference errors. `eval_expr` runs it on one supplied deal. Use explicit seat arguments or a bound actor. |
| [Standard definitions](22_standard_definitions.md) | The registry exposes versioned standard functions and constants. A pattern helper or history predicate in Python is not automatically callable from an expression. |
| [Public meanings](23_public_call_meanings.md) | The loader, validator and compiler are separate functions. Pass the same imports and registry to checking and evaluation. |
| Finite queries | `eval_over_worlds` and `possible_values` operate on the exact sequence of deals **provided by the caller**. They do not build an observer view, solve for deals or verify completeness. The budget counts deals. |

Use an exhaustive input set for logical conclusions. An empty list yields
`Conflict` for a valid Boolean query even if the caller merely failed to
find samples. A nonempty sample on which every item agrees establishes
agreement only on those items. S4 must separate sampling failure from
proof and carry the observer, prefix, versions and missing evidence forward.

### Known limits

- Check that a condition has type `Bool` before evaluating it. Currently
  `eval_over_worlds` can interpret a nonzero integer as true. Comparisons
  can mix types such as seat S and suit S, and rank ordering uses string
  order. Use valid single rank symbols (including T) and avoid rank ordering
  in expressions until these checks are enforced.
- `compile_definition_registry` collects custom signatures and checks some
  dependency cycles. Its placeholder functions return `None` even for a
  constant-true body. Do not evaluate expressions using custom definitions
  through this path. Pin standard references explicitly. The current resolver
  also accepts unique unimported short names.
- Explicit public variables can be quantified over the supplied prefix.
  Branch-local variables currently close inside their branch. Subsequent
  branch refinement, frame lifetime checks and observer queries remain
  incomplete. The public meaning itself cannot refer to `Observer`.

## Type model

Use strong types. A definition has a subject, typed parameters and a result.
Bind each reference to a specific definition and version so a partnership can
use a local predicate alongside a standard one. Subject arguments can be
omitted when already bound. Define each condition once, then use it both to
test a complete world and to constrain possible worlds. A complex evaluator
can test candidate completions even when direct constraint propagation is
unavailable.

| Family | Objects and operations |
| --- | --- |
| Scalars | Boolean, integer, bounded integer, exact number, enum, ordered enum, text and typed identifiers. Compare and calculate within compatible units. Make cross-scale conversions explicit. |
| Collections | Sets, sequences, multisets, tuples, vectors, maps, records, variants, intervals and unions of intervals. Support membership, projection, set algebra, ordering by a key, aggregation and finite quantification. Preserve ties, multiplicities and correlations when they matter. |
| Bridge values | Seat, relative seat, partnership, suit, rank, card and card set. Resolve a relative seat against an explicit reference. A suit differs from a contract denomination, which also admits NT. |
| Holdings and deals | A holding fixes the ranks of one suit. A pattern constrains a holding. A hand has 13 distinct original cards. A complete deal partitions all 52 cards into four hands. A partial deal retains known cards and joint constraints. |
| Auction and context | A bid has a level and denomination. A call can also be Pass, double or redouble. An event records a call, seat, position and origin. Use only the auction prefix and disclosures visible at the specified time. Keep the current bid, final contract and hypothetical target distinct. |
| Expressions | Typed variables, parameters, functions, predicates, definition references and conditions. A predicate produces a Boolean in one fully specified world. Preserve its whole expression through inference. |
| Results | An optional value can be known to be absent. A possible-value set can describe several alternatives. A query returns a proved result or a diagnostic. |

### Incomplete information

For any expression `e`, `PossibleValues(e, I)` contains the values taken by
`e` in worlds compatible with the observer's information `I`. It may be
represented by constraints. Query related variables as a tuple. For example,
the length pairs {(5,3), (3,5)} exclude (5,5). The separate projections
{3,5} and {3,5} lose that fact.

For Boolean expressions the possible results {true}, {false}, {true,false}
and the empty set give [the four verdicts](08_roadmap_todo.md#agreed-evaluation-outcomes)
`True`, `False`, `Unknown` and `Conflict`, respectively. A known void has an
empty holding and no highest rank. A missing definition or a solver timeout
produces a diagnostic. One sampled completion cannot certify a universal claim.

## Lengths across suits and seats

Let `L[p,s] = Len(p,s)` denote original lengths. Every row and column totals
13 in a complete deal. The following is a synthetic length table.

| Seat | ♠ | ♥ | ♦ | ♣ |
| --- | --- | --- | --- | --- |
| North | 3 | 5 | 2 | 3 |
| East | 4 | 2 | 4 | 3 |
| South | 5 | 2 | 3 | 3 |
| West | 1 | 4 | 4 | 4 |

| Type | Query | Value | Information retained |
| --- | --- | --- | --- |
| `Shape` | `ShapeOf(North)` | (3,5,2,3) | One seat, indexed by suit in ♠♥♦♣ order |
| `UnorderedShape` | `SortLengths(ShapeOf(North))` | (5,3,3,2) | The same four lengths in descending order, including repeats, without suit identity |
| `Distribution` | `DistributionOf(♠)` | (3,4,5,1) | One suit, indexed by seat in North, East, South, West order |

Only a `Shape` supports suit indexing. A `Distribution` supports seat
indexing. Card ownership at each rank is finer information than either.

### Expand

`SortLengths` maps a `Shape` to one `UnorderedShape`. The reverse query
`Expand(u)` returns the **set of distinct ordered shapes** whose lengths
sort to `u`. Thus `s IN Expand(u)` exactly when `SortLengths(s) = u`.
Sorting loses suit identity, so expanding a sorted shape includes the
original without identifying which member it was.

There are 560 ordered shapes and 39 unordered shapes. For 5332 there are
four choices for the five-card suit and three remaining choices for the
doubleton, giving 12 shapes. Adding `Len(North,♥) = 5` leaves three.
An expansion assigns no probabilities and generates no actual cards.
Use tuples for lengths of ten or more.

## Rank sets and holding patterns

`Top(n)` takes the first n ranks in AKQJT98765432, for 0 ≤ n ≤ 13.
`Top(0)` is empty. `Top3 = Top(3) = {A,K,Q}` and
`Top6 = Top(6) = {A,K,Q,J,T,9}`.
`TopCount(p,s,n)` counts the intersection with the holding.
`HasTop3(p,s)` means that at least one of A, K or Q is present.

| Pattern slot | Eligible ranks |
| --- | --- |
| A literal rank | That rank alone |
| `x` | One small card in {2,3,4,5,6,7,8}, the complement of Top6 |
| `?` | Any one rank, including a small card or a top rank |

Each slot consumes one distinct card. Reserve literal cards and respect
all other known ownership and length constraints. A complete holding
pattern specifies its length. For example, `QJx` admits QJ8 and excludes
QJ9. `QJ?` also admits QJ9 and AQJ. Slots constrain membership, independent
of the display order of the completed holding.

When constructing a representative example, try the lowest available small
card first for each `x`, skipping choices that prevent a valid completion.
With 2 already taken in this suit and no further constraints, `AKxx` can
be illustrated by AK43. Matching and inference retain every legal assignment.
Never use this display convention as evidence or as a training distribution.
Different assignments to identical slots must not multiply a deal's weight.

## Counts and auction history

- **ControlPoints** counts two points for each ace and one for each king.
  Q, J, shortages and trump status add nothing. This is separate from
  first- and second-round controls and profile-specific adjusted values.
- **BidSteps(a,b)** returns the signed integer `BidRank(a) − BidRank(b)`.
  Rank the 35 bids from 1♣ through 7NT, with ♣, ♦, ♥, ♠, NT in each level.
  The range is −34 through +34. Equal bids give zero. Pass, double and
  redouble have no bid rank. The sequence 2♥, 2♠, 2NT, 3♣ gives
  `BidSteps(2♠,2♥) = 1` and `BidSteps(2♠,3♣) = −2`.
- **IsPassedHand(p)** checks for a previous classical `OpenPass` by p in
  the observed auction prefix. The player passed when the auction was
  still unopened. Earlier passes by others are allowed. A pass after
  either side opened does not establish this status. An earlier qualifying
  pass remains effective after the opening. A call tagged `NoMeaning` (for
  example, an automatic simulator pass) alone supplies no evidence of a
  player's decision. The predicate itself makes no universal point-range
  promise.

## Variables, binding and scope (S1.2)

### Seat roles and observation time

The core semantics do not keep an ambiguous global `Self`. Separate the four
roles explicitly. Authoring syntax may offer a shorthand only if it resolves
statically to the enclosing block's explicit `Subject`.

| Role | Meaning | Permitted layer |
| --- | --- | --- |
| `Actor` | The seat that made call event `e` (`e.Seat`). | Public call meanings |
| `Subject` | The seat constrained by a predicate or disclosure block (may be omitted inside single-hand predicates when already bound). Defaults to `Actor` inside a call meaning, and must be written explicitly for partner or joint conditions. | Predicates and call meanings |
| Relative seats | `PartnerOf(p)`, `LHO(p)`, `RHO(p)` and `SideOf(p)`, always resolved against an explicit anchor seat. | All layers |
| `Observer` | The seat holding information set `I` during inference (`PossibleValues(e, I)`). | Inference queries only |

A public call meaning must be the same objective statement for all four
seats. Referencing `Observer` inside a public call meaning is a static
scope error. Likewise, an observer's private deduction must never overwrite
shared public evidence (**no observer leakage**). For example, if South holds
♠AKQ after North shows `EXISTS m IN Majors (Len(N, m) >= 5 AND HasTop3(N, m))`,
South can deduce that only hearts qualify. Both majors remain possible
from the public evidence alone. The notation `PossibleValues(m, I_S)`
in A1 refers to the possible witnesses of this specific condition. To
compute them, test the whole condition with each major in turn. A local
variable cannot be referenced outside its quantifier.

Keep three auction times distinct:

- `Before(e)`: the public auction prefix immediately prior to event `e`, used
  for preconditions such as `IsPassedHand(Actor)` and `UnopenedBefore(e)`.
- `After(e)`: the prefix including `e`, when the disclosed meaning becomes
  public evidence.
- `QueryTime(t)`: the moment an observer evaluates a query over `I`.

Original-deal ownership `Has(p, s, r)` is time-invariant. History predicates
must bind to an explicit prefix time.

### Lexical quantifier scope

Variables bound by `EXISTS`, `FORALL`, `UNIQUE` (exactly one), `FILTER` and
`LET` live strictly inside their own body. They cannot escape into adjacent
or later clauses.

- **Correlated binding:** `EXISTS m IN Majors (Len(Actor, m) >= 5 AND HasTop3(Actor, m))`
  requires one suit `m` to satisfy both conditions together.
- **Unrelated quantifiers (different meaning):**
  `(EXISTS m1 IN Majors (Len(Actor, m1) >= 5)) AND (EXISTS m2 IN Majors (HasTop3(Actor, m2)))`
  allows ♠98765 ♥A32.
- **No shadowing:** nested scopes may not reuse an already bound variable
  name. Writing `EXISTS m ... (EXISTS m ...)` is a static error; use distinct
  names such as `m1` and `m2`.
- **At least vs exact:** `EXISTS` admits multiple qualifying suits (counting
  a deal once even when both majors qualify). Use `UNIQUE` (equivalently
  `Count(...) = 1`) to require exactly one.
- **Non-disclosure of witnesses:** truth of an existential statement in `I`
  does not select or publish a concrete witness.

### Cross-call variables (`PublicVar`) and branch-local binding

Use a **`PublicVar`** when an unknown typed value must stay consistent
across multiple calls (for example, an unknown major in Multi 2♦ or an unknown
minor in a Michaels overcall).

Each `PublicVar` carries a unique identifier tied to its introducing call
event and frame (`frame:<id>@<e>`), a static type with an initial domain
`D`, and an owning seat or side. Its lifecycle is derived from accumulated
constraints rather than destructive assignment: `Introduced` (multiple values
in `D`), `Narrowed` (some excluded), `Resolved` (singleton domain) or `Open`
(still multiple values at auction end or query time).

Across an auction prefix introducing `v1 IN D1, v2 IN D2, ...` with
constraints `C1, C2, ...`, the public meaning is semantically equivalent to a
single joint existential statement:

```text
EXISTS v1 IN D1, v2 IN D2, ... (
    C1(v1, v2, ...) AND C2(v1, v2, ...) AND ...
)
```

Later calls that narrow or fix `v` automatically combine with all prior
constraints on `v`. A variable that remains `Open` at the end of the auction
stays existentially quantified during inference; never instantiate it to a
single guessed suit before solving or sampling.

A `PublicVar` may be introduced **inside a single alternative (variant)**
when it does not apply to every branch. For example, a Multi 2♦ meaning with
a weak-two-major branch and a strong-balanced branch introduces `v` only inside
the weak-two branch:

```text
(Branch = Weak2M AND EXISTS v IN Majors (Len(Actor, v) >= 6 AND ...))
OR
(Branch = StrongBal AND Balanced(Actor) AND HCP(Actor) IN [20, 22])
```

### Representing undetermined suits

Distinguish five cases strictly:

| Case | Representation | Example |
| --- | --- | --- |
| Known concrete suit | `Suit` (`S`, `H`, `D`, `C`) | Transfer 2♦ → `H` |
| Derived relative suit | `OtherMajor(s)` / `OtherMinor(s)` | `OtherMajor(H) = S`; linked if `s` is a `PublicVar<Majors>` |
| Constrained unknown suit | `PublicVar<Suit>` with domain `D ⊆ Suits` and constraints | Multi 2♦ weak-two branch (`v IN Majors`); Michaels over 1♥ (`v IN Minors`) |
| Absent / not applicable | `Option<Suit> = Absent` | 1NT opening (`target_suit = Absent`) |
| Missing meaning or definition | Diagnostic (`MissingMeaning` / `MissingDefinition`) | Unannotated opposing call (never treated as `v IN Suits`) |

`OtherMajor(s)` requires `s` to be restricted to `Majors`, and
`OtherMinor(s)` requires `Minors`. Passing a wrong suit family, `NT`
(a denomination, not a suit) or omitting a required reference suit is a
static error.

### Scope hierarchy

1. **Standard definitions (`std::`)** — immutable, versioned definitions.
2. **Profile / partnership scope (`profile:<id>@<ver>::`)** — local
   agreements and custom predicates. No implicit shadowing of `std::`.
3. **Cross-call frame scope (`frame:<id>@<e>`)** — holds `PublicVar` slots
   and partnership commitments. Closing or superseding a frame ends the
   interactive context (such as an ask or transfer), while already
   established hand constraints remain in the public evidence set.
4. **Single-call disclosure scope (`call:<e>`)** — binds `Actor = e.Seat`,
   `Before(e)`, `After(e)` and default `Subject = Actor`.
5. **Local expression scope** — `EXISTS`, `FORALL`, `UNIQUE`, `LET` and
   `FILTER`.

### Valid and invalid binding examples

- **Valid:** `EXISTS m IN Majors (Len(Actor, m) >= 5 AND HasTop3(Actor, m))`
- **Invalid (dangling variable):**
  `(EXISTS m IN Majors (Len(Actor, m) >= 5)) AND HasTop3(Actor, m)`
- **Invalid (shadowing):**
  `EXISTS m IN Majors (Len(Actor, m) >= 4 AND EXISTS m IN Majors (HasTop3(Actor, m)))`
- **Invalid (observer leakage):** `Len(Actor, S) > Len(Observer, S)` in a
  public call meaning
- **Invalid (suit-family mismatch):** `OtherMajor(C)`, `OtherMajor(NT)`, or
  unanchored `oM`

## Logical composition, alternatives, exclusions and call origins (S1.3)

### Joint logical evaluation and diagnostics

Logical connectives are `AND`, `OR` (inclusive by default), `EXACTLY_ONE`
/ `XOR` (explicitly mutually exclusive), `NOT`, `IMPLIES` (`A → B`,
equivalent to `(NOT A) OR B`) and `IFF` (`A ↔ B`).

Under incomplete information `I`, evaluate composite formulas **jointly over
the same compatible world set `W(I)`**. Do not map each sub-expression to one
of the four verdicts independently and combine them through a truth table.

| Condition | Result when `W(I)` is nonempty | Result when `W(I)` is empty |
| --- | --- | --- |
| `P` (e.g. `Len(N,♥) >= 5`), mixed worlds | `Unknown` | `Conflict` |
| `NOT P` (same mixed worlds) | `Unknown` | `Conflict` |
| `P OR NOT P` | `True` | `Conflict` |
| `P AND NOT P` | `False` | `Conflict` |

`False` means compatible worlds exist and every one violates the condition.
`Conflict` means `W(I)` itself is empty (no compatible world satisfies the
observed evidence). Keep diagnostics strictly outside the four logical
verdicts: `InvalidExpression`, `MissingDefinition`, `MissingMeaning` and
`SolverInconclusive` (timeout, budget exhaustion or unsupported propagation)
must never be collapsed into `False` or `Conflict`.

### Alternatives and private branches

A call meaning may contain an `AlternativeSet` of named branches
`B1, B2, ...`, each with an optional label and a condition (which may
introduce branch-local `PublicVar` bindings per S1.2).

- **Inclusive by default:** the meaning of an `AlternativeSet` is
  `B1 OR B2 OR ... OR Bk`. Require mutual exclusivity (`EXACTLY_ONE` /
  `disjoint: true`) only when the agreement explicitly states it.
- **No private branch disclosure:** the public record stores the whole
  `AlternativeSet`, never the branch label or index privately selected by
  the bidder.
- **Rare is still admissible:** labeling a branch rare does not exclude it
  from the hard disjunction. Frequency and weighting belong in Layer 6.

### Exclusions, exceptions and default closed-world negative inference

Separate hard rules from soft preferences:

1. **Hard public exclusion (`AND NOT E`):** a disclosed deterministic rule
   that rules out a class of hands.
2. **Rule exception (`A except E`):** flattens to `A AND NOT E` (or
   `(E AND fallback) OR (NOT E AND A)` when redirected), so inference never
   depends on hidden rule ordering.
3. **Soft preference or tendency:** never encode “usually”, “rarely” or
   policy preferences as hard `AND NOT E`. Keep them out of hard public
   meanings so they cannot create false `Conflict`s in S4.

**Default closed-world negative inference.** Because most bridge auctions
define an explicit priority ordering among competing calls, negative
inference is **closed by default**: when a call `c` is selected over
higher-priority calls `H(c)` whose hard conditions are defined in the same
auction context, choosing `c` implicitly adds
`AND NOT (OR_{h IN H(c)} Condition(h))`. Opt out explicitly (open-world /
discretionary) when two calls overlap freely or follow a mixed strategy.
Do not negate soft preferences or undefined (`UnknownMeaning`) sibling calls.

### Call origins

Classify each call event `e` into one of three origins:

| Origin | Semantic effect on public evidence | Notes |
| --- | --- | --- |
| `Deliberate` | Applies the disclosed meaning `M(e)`. When no new restriction is disclosed, `M(e)` is the **full admissible set carried over from that player's previous call** (adds `TRUE` incrementally, preserving prior constraints). | Counts as a real player decision (for example, a deliberate `OpenPass` establishes `IsPassedHand(Actor)` even with no extra point ceiling). |
| `NoMeaning` | Supplies **no** semantic evidence and establishes **no** player decision (adds `TRUE`, does not set `IsPassedHand`). | Replaces the provisional `AutoSimulator` label; covers simulator auto-filled passes and other non-decision placeholders. |
| `UnknownMeaning` | Emits a `MissingMeaning(e)` diagnostic and flags `incomplete_evidence`. | Never treated silently as a complete `Deliberate` no-restriction call or as a `Conflict`. |

### Seat, partnership and auction facts

- **`SeatFact`:** constrains one seat `p` (e.g. `Len(N,♥) >= 5`,
  `HCP(S) IN [15,17]`, `IsPassedHand(N)`).
- **`PartnershipFact`:** jointly constrains both partners and must not be
  split into independent seat ranges (e.g. `Len(N,♠) + Len(S,♠) >= 8`,
  `CombinedHCP(NS) >= 25`, or “at least one of N/S holds ♠A”).
- **`AuctionFact`:** describes the shared auction context (e.g.
  `UnopenedBefore(e)`, `ForcingStatus = GameForcing`, vulnerability, dealer,
  `AgreedTrump`). Forcing status governs obligations in later bidding (and
  game forcing does not exclude slam) without imposing hidden card
  constraints beyond any explicitly disclosed requirements.

## Definitions, versioning, evaluation contract and acceptance suite (S1.4)

### Definition signatures, namespaces and versions

Every reusable predicate, function or measure is registered with:

- **Fully qualified reference:** `namespace::name@version` (for example,
  `std::HasTop3@1`, `std::ControlPoints@1`,
  `profile:daqiush_2over1::AbsoluteMax@1`).
- **Typed pure signature:** explicit subject slot (when applicable, e.g.
  `Seat`), typed parameters and typed result. Definitions must be pure: no
  hidden randomness, no `Observer` access and no mutation of public state.
- **Immutable versions:** changing a definition's formula requires a new
  version so historical auction records and S5/S6 datasets stay reproducible.
- **No implicit override:** a local definition never shadows `std::`. Short
  names resolve only inside an explicit import mapping; conflicting imports
  produce `AmbiguousRef`.
- **Black-box evaluators (`check_only`):** complex evaluators such as K–R may
  declare `mode = "check_only"` to test complete candidate worlds without
  exposing constraint-propagation rules.
- **No recursion:** S1 permits acyclic definition graphs (DAGs) only, so
  static expansion and type checking terminate.

### Partial-information evaluation contract

Every query takes `(expr, I)` where the information context `I` specifies:

- `observer`: one seat `p`, an explicit `PublicOnly` view (zero private
  cards), or an explicitly labeled `OracleFullDeal` offline-analysis view
  (never substituted for an ordinary seat view).
- `query_time`: auction prefix `t`.
- `evidence`: all `Deliberate` meanings (including default closed-world
  negations across explicit priority orderings), accumulated `PublicVar`
  constraints and the observer's visible cards (`Has(...)`).
- `incomplete_evidence`: Boolean flag plus any `UnknownMeaning(e)` event IDs.
- `budget`: explicit step/time limit.

A Boolean query returns either a logical verdict in
`{True, False, Unknown, Conflict}` or a diagnostic in
`{InvalidExpression, MissingDefinition, AmbiguousRef, SolverInconclusive}`.
A value query returns either `PossibleValues(expr, I)` (as a joint tuple set
or constraint when multiple variables are requested) or a diagnostic. Attach
`incomplete_evidence` and the exact `definition_versions` used to every result.

Soundness invariants:

1. **Samples can disprove universality, not prove it:** one compatible
   satisfying world rules out `False`; one violating world rules out `True`;
   both prove `Unknown`. Exhausting a search budget without proof must return
   `SolverInconclusive`, never `True`, `False` or `Conflict`.
2. **Logic is independent of weights:** hard compatibility over `W(I)` is
   unweighted set membership; sampling weights and posteriors belong in
   Layer 6 and must never alter logical verdicts for a fixed `I`.
3. **Information monotonicity:** adding valid evidence `I' ⊇ I` can only
   shrink `W(I') ⊆ W(I)`. `True` and `False` stay fixed or turn into
   `Conflict`; `Unknown` may narrow to any of the other three; `Conflict`
   persists until an erroneous constraint is retracted.

### S1 acceptance suite

These six scenarios define the target acceptance criteria. The similarly
named [kernel tests](../backend/tests/test_semantics_kernel.py) cover parts
of each scenario. See [test coverage](06_testing.md#offline-semantics-kernel)
for the difference between finite examples and full acceptance.

| ID | Scenario | Key input / condition | Expected outcome |
| --- | --- | --- | --- |
| A1 | Correlated existential (5+ major with top-3) | `EXISTS m IN Majors (Len(N,m) >= 5 AND HasTop3(N,m))` | ♠98765 ♥A32 → `False`; both majors qualify → `True` (counted once); S holding ♠AKQ → `PossibleValues(m, I_S) = {H}` while `PublicOnly` retains `{H,S}`; S holding ♠AKQ ♥AKQ → `Conflict`. |
| A2 | Correlated disjunction (non-truth-functional) | Nonempty `W(I)` where `P = (Len(N,H) >= 5)` and `NOT P` are each `Unknown` | `P OR NOT P` → `True`; `P AND NOT P` → `False` (not `Conflict`). |
| A3 | Branch-local `PublicVar` (simplified Multi 2♦) | `(EXISTS v IN Majors (Len(N,v)>=6 AND HasTop3(N,v))) OR (Balanced(N) AND HCP(N) IN [20,22])` | Subsequent `2H–2S` resolves `v = S` with length/top-3 constraints intact; ending immediately leaves `v` existentially `Open`. |
| A4 | Closed-world negative inference and call origins | Explicit priority `[1H, 1S]`; `NoMeaning`, `Deliberate` (previous full set) and `UnknownMeaning` | `1S` negates `1H`'s hard condition; `NoMeaning` Pass does not set `IsPassedHand`; `Deliberate` Pass sets `IsPassedHand` and retains the prior set; `UnknownMeaning` emits `MissingMeaning` and `incomplete_evidence = true`. |
| A5 | Static errors and diagnostics | Dangling variable, nested shadowing, `Observer` inside public meaning, `OtherMajor(C)`, `OtherMajor(NT)`, `BidSteps(Pass,1C)`, conflicting imports, solver timeout | First six → `InvalidExpression`; conflicting imports → `AmbiguousRef`; timeout → `SolverInconclusive` (never `Conflict`). |
| A6 | S1.1 values, patterns and joint tuples | `BidSteps`, `ControlPoints`, `QJx`/`QJ?`, `Expand(5332)`, joint length pairs | `BidSteps(2S,2H)=1`, `BidSteps(2S,3C)=-2`, `ControlPoints(AKQJ)=3`; `QJx` excludes `QJ9`; `\|Expand(5332)\|=12` (3 with `Len(N,H)=5`); `{(5,3),(3,5)}` excludes `(5,5)`. |

## Existing implementation boundaries

The signed bid formula matches [compare_contract_bids](../backend/engine/calls.py).
The existing [steps_between](../backend/engine/call_space.py) measures
positive upward steps from an anchor and has different argument semantics.
[Zar scoring](../backend/engine/zar.py) already uses the A/K weights.
The current [hand parser](../backend/engine/cards.py) handles an X placeholder
in some inputs. The pattern rules above belong to the new semantics.
