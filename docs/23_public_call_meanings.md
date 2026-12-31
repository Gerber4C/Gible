# Public Call Meanings (`PublicAuctionRecord`)

**S3 — Public call meanings.** The [offline Python implementation](../backend/semantics/public_record.py)
reads JSON and compiles hand constraints using [S1 expressions](21_shared_semantics.md)
and [S2 definitions](22_standard_definitions.md). The specification below
also describes intended guarantees that the current checks only partly
enforce. YAML, profile export and integration with the live bidding engine
remain future work.

## Current implementation

From `backend`, load a trusted JSON object or pass a `Path` to
`load_public_record_json`. Loading only decodes the file. Call
`validate_public_record` separately before compiling. The checks are written
in Python. There is no standalone JSON Schema or complete structural validator.

**Use JSON objects for every fact expression and priority condition.**
The compiler skips a string such as `"HCP(N) >= 15"`. A branch with no
remaining facts becomes true, even when validation reported success.
Missing deliberate disclosures, non-Boolean facts, malformed variable
domains and extra fields also require independent checks. Keep private data
out of the input, including free text. A list of forbidden keys cannot
establish that the whole record is public.

The compiler uses **all** supplied events. To query an earlier time, give
it only the visible prefix and the applicable definitions. It binds
`actor` to the seat of each event, combines branch facts, quantifies
public variables and excludes supplied higher-priority hard conditions
in closed-world mode. It does not infer future calls, resolve the full
frame lifecycle or construct an observer's compatible deals.

---

## 1. Top-level record: `PublicAuctionRecord`

`PublicAuctionRecord` is an **immutable, append-only** record of an auction
prefix or completed auction. Editing or undoing an earlier call truncates the
prefix and produces a new record rather than mutating or retracting prior
constraints in place.

| Field | Meaning | Constraints |
| --- | --- | --- |
| `schema_version` | Schema identifier (e.g. `"gible.public_auction/v1"`) | Required for S5/S6 dataset reproducibility. |
| `deal_id` *(optional)* | Opaque identifier linking to offline datasets | Must **not** contain actual hands, `Observer` cards or ground truth. |
| `table` | `dealer` (`N`/`E`/`S`/`W`), `vulnerability` (`None`/`NS`/`EW`/`Both`), optional `seats` metadata (`system_label`, `profile_ref` per partnership) | `profile_ref` is optional. Manual input requires **no** executable profile; NS and EW may use different systems or pure manual notes. |
| `definition_imports` | Explicit mapping from short names to `namespace::name@version` | Pins exact definition versions and prevents `AmbiguousRef`. |
| `decision_points` *(optional)* | Reusable ordered lists of competing `{call, hard_condition}` entries keyed by `Before(e)` auction context | Eliminates repeating `AND NOT ...` negations across lower-priority calls (see §2). |
| `events` | Chronological list of `CallEvent` objects (`pos = 0, 1, 2, ...`) | Must follow legal clockwise turn order from `dealer`. |

---

## 2. Per-call event: `CallEvent`

| Field | Meaning | Constraints |
| --- | --- | --- |
| `pos` | Zero-based position in the auction | Contiguous `0..n-1`. |
| `seat` | Acting seat (`Actor = e.Seat`) | Must match clockwise turn from `dealer`. |
| `call` | `Pass`, `X`, `XX`, or `Bid(level: 1..7, denom: C\|D\|H\|S\|NT)` | Must be legal given `Before(e)`. |
| `origin` | `Deliberate` \| `NoMeaning` \| `UnknownMeaning` | Exact S1.3 three-way classification. |
| `source` | Provenance: `manual` \| `profile_replay` (optional `profile_ref`, `gadget_id`, `author`, `note`) | Metadata only; S4 evaluates both sources identically. |
| `disclosure` | Structured public meaning | **Present iff `origin == Deliberate`**; forbidden on `NoMeaning` and `UnknownMeaning`. |

### `disclosure` contents

- `is_open_pass` *(derived, not authored)*: `true` iff
  `origin == Deliberate AND call == Pass AND UnopenedBefore(e)`. A `NoMeaning`
  Pass never establishes `IsPassedHand(Actor)`. The validator reports the
  qualifying positions in `open_passes`.
- `public_vars` *(optional)*: new cross-call `PublicVar` declarations
  introduced at this event (`id`, `type`, `domain`, `owner`, `frame_id`).
- `alternatives` (`AlternativeSet`): `branches` list (default inclusive `OR`;
  set `disjoint: true` only when the agreement explicitly guarantees mutual
  exclusivity).
  - Each branch may contain an optional documentation `label`, optional
    branch-local `local_public_vars` (such as `v IN Majors` inside a Multi 2♦
    weak-two branch), and hard `facts` tagged `SeatFact` or
    `PartnershipFact` (with exceptions already flattened to `AND NOT E`).
  - **No private branch leakage:** never store which branch index or label
    the bidder actually held.
  - An empty `facts` list (or `TRUE`) on a `Deliberate` call keeps the full
    admissible set carried over from that player's previous call while still
    counting as a real player decision.
- `priority_context` *(optional)*: supports S1.3 default closed-world
  negative inference without forcing authors to list every competing call:
  - `mode`: `closed_world` (default) \| `open_world` (explicit opt-out for
    discretionary, overlapping or mixed-strategy calls).
  - Optional reference to a shared `decision_point_id` or inline
    `higher_priority_calls` (`[{call, hard_condition}]`).
  - Complex hard boundaries may be authored directly in `facts` without
    filling `priority_context`.
  - When `priority_context` is omitted or provides no higher-priority calls
    under `closed_world`, validation **does not fail**: no extra negation is
    added, and a non-blocking informational notice records that no
    higher-priority sibling conditions were supplied.
  - Never negate soft preferences or `UnknownMeaning` siblings (emit a
    `partial_priority_negation` notice if a sibling lacks a known hard
    condition).
- `auction_facts` *(optional, effective at `After(e)`)*: `ForcingStatus`
  (`NonForcing`, `OneRoundForcing`, `GameForcing`, `Signoff`, `Invitational`
  — `GameForcing` never excludes slam), `AgreedTrump`, `FrameAction`
  (`Open`, `Update`, `Close`), `Alertable`, and human-facing
  `ExplanationText` (never parsed by S4).

---

## 3. Validation rules (before entering S4/S5)

1. **Auction legality:** valid turn rotation from `dealer`, legal bids
   (`BidSteps > 0`), legal `X`/`XX`, valid terminal pass structure (partial
   prefixes permitted for mid-auction queries).
2. **Information boundary:** reject any hidden-card fields (`hands`,
   `full_deal`, `partner_hand`), any `Observer` reference, and any private
   `chosen_branch` field.
3. **Origin invariants:** `NoMeaning` and `UnknownMeaning` carry no
   `disclosure`. `NoMeaning` supplies no evidence and never sets
   `IsPassedHand`. `UnknownMeaning` emits `MissingMeaning(pos)` and sets
   `incomplete_evidence = true`.
4. **Scope, binding and versions:** enforce S1.2/S1.4 rules — `PublicVar`
   declared before use, no shadowing, `OtherMajor`/`OtherMinor` suit-family
   guards, no `AmbiguousRef`, and frame closure ends interactive context
   without dropping established hand constraints.

---

## 4. Equivalence with profile replay

When an executable profile replays an auction (S7 / future adapter for
[replay.py](../backend/engine/replay.py)), it emits the same
`PublicAuctionRecord` with `source = profile_replay`. A manual record and a
profile-replay record over the same `table` and call sequence are
**semantically equivalent** iff their derived S4 hard-constraint formulas
(including existential closure over `PublicVar`s, `NoMeaning`/`UnknownMeaning`
flags and closed-world negations) admit the **exact same set of complete
deals** under `PublicOnly`. Differences in `label`, `ExplanationText` or
authoring style do not break equivalence.

The current `check_record_equivalence(a, b, candidate_deals)` compares only
the two compiled Boolean results on the deals supplied by the caller.
A mismatch gives a counterexample. Agreement on a sample cannot prove
equivalence. In particular, `NoMeaning` and `UnknownMeaning` can admit the
same deals with different missing-evidence flags. Compare the table,
auction, origins and validation reports separately. A source label of
`profile_replay` alone does not run an executable profile.

---

## 5. Minimal illustrative record (manual, no profile required)

```json
{
  "schema_version": "gible.public_auction/v1",
  "table": { "dealer": "N", "vulnerability": "None" },
  "definition_imports": {
    "IsBalanced": "std::IsBalanced@1",
    "HCP": "std::HCP@1"
  },
  "events": [
    {
      "pos": 0,
      "seat": "N",
      "call": "1NT",
      "origin": "Deliberate",
      "source": { "kind": "manual" },
      "disclosure": {
        "alternatives": {
          "disjoint": false,
          "branches": [
            {
              "facts": [
                {
                  "scope": "SeatFact",
                  "expr": {
                    "op": "and",
                    "args": [
                      { "call": "IsBalanced", "args": [{ "actor": true }] },
                      {
                        "op": "in",
                        "left": { "call": "HCP", "args": [{ "actor": true }] },
                        "right": { "op": "interval", "min": { "lit": 15 }, "max": { "lit": 17 } }
                      }
                    ]
                  }
                }
              ]
            }
          ]
        },
        "auction_facts": [{ "frame_action": "Open", "frame_id": "1nt@0" }]
      }
    },
    { "pos": 1, "seat": "E", "call": "Pass", "origin": "NoMeaning", "source": { "kind": "manual" } },
    { "pos": 2, "seat": "S", "call": "2C", "origin": "UnknownMeaning", "source": { "kind": "manual" } }
  ]
}
```

This synthetic 1NT promises a balanced hand and 15–17 HCP. It does not
encode any profile's upgrade or downgrade exceptions. East supplies no
hand evidence. South's unknown meaning leaves the evidence incomplete.
The [regression test](../backend/tests/test_semantics_kernel.py) reads the
JSON above directly and checks six complete deals.

### Running the example

Save the JSON above as `auction.json` in the working directory. Run the
following from `backend` with Python. Keep the validation report alongside
the compiled constraint so missing evidence survives the conversion.

```python
from pathlib import Path
from semantics import (
    check_expr, compile_auction_constraint, eval_expr,
    load_public_record_json, validate_public_record,
)

record = load_public_record_json(Path("auction.json"))
report = validate_public_record(record)
if not report.ok:
    raise ValueError(report.diagnostics)
imports = record["definition_imports"]
expr = compile_auction_constraint(record)
checked = check_expr(expr, imports=imports)
assert checked.ok and checked.result_type == "Bool"
assert set(checked.definition_versions) == {"std::HCP@1", "std::IsBalanced@1"}
assert report.incomplete_evidence and report.missing_events == (2,)

def accepts(deal):
    return eval_expr(expr, deal, imports=imports)
```

Pass a complete `semantics.Deal` to `accepts`. The result describes
compatibility with this record's known constraints. No probability or
observer-specific inference is implied.
