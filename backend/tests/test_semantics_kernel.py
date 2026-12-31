"""Integration tests covering selected A1-A6 scenarios in the offline S1-S3 kernel."""

from fractions import Fraction
import json
from pathlib import Path

import pytest

from engine.hand_quality import assess_quality
from engine.cards import Hand
from engine.zar import evaluate_zar

from semantics import (
    Deal,
    DiagnosticCode,
    Origin,
    Seat,
    Side,
    Suit,
    Verdict,
    bid_steps,
    check_expr,
    check_record_equivalence,
    compile_auction_constraint,
    compile_definition_registry,
    distribution_of,
    eval_expr,
    eval_over_worlds,
    expand_unordered_shape,
    is_passed_hand,
    load_public_record_json,
    match_holding_pattern,
    parse_call,
    possible_values,
    representative_holding,
    shape_of,
    unordered_shape_of,
    validate_public_record,
)


def _deal(n: dict[str, str], e: dict[str, str], s: dict[str, str], w: dict[str, str]) -> Deal:
    return Deal.from_compact({"N": n, "E": e, "S": s, "W": w})


def _make_sample_deals() -> list[Deal]:
    # D0: N has 5 spades (98765), 3 hearts (A32) -> fails correlated major 5+ with top3!
    d0 = _deal(
        {"S": "98765", "H": "A32", "D": "876", "C": "54"},
        {"S": "AKQ", "H": "KQJ", "D": "AKQ", "C": "AKQ2"},
        {"S": "432", "H": "654", "D": "5432", "C": "876"},
        {"S": "JT", "H": "T987", "D": "JT9", "C": "JT93"},
    )
    # D1: N has 5 spades (AKQ32) AND 5 hearts (AKQ32) -> both majors qualify (counted once)
    d1 = _deal(
        {"S": "AKQ32", "H": "AKQ32", "D": "32", "C": "2"},
        {"S": "987", "H": "987", "D": "AKQ", "C": "AKQ3"},
        {"S": "654", "H": "654", "D": "987", "C": "9876"},
        {"S": "JT", "H": "JT", "D": "JT654", "C": "JT54"},
    )
    # D2: N has 3 spades, 5 hearts (A5432) -> only hearts qualify; S holds spade AKQ
    d2 = _deal(
        {"S": "432", "H": "A5432", "D": "432", "C": "32"},
        {"S": "987", "H": "987", "D": "AKQ", "C": "AKQ4"},
        {"S": "AKQ", "H": "6", "D": "98765", "C": "9876"},
        {"S": "JT65", "H": "KQJT", "D": "JT", "C": "JT5"},
    )
    # D3: N balanced 16 HCP (no 5-card major)
    d3 = _deal(
        {"S": "AQ32", "H": "KJ3", "D": "Q43", "C": "AT3"},
        {"S": "987", "H": "987", "D": "AK2", "C": "KQ42"},
        {"S": "654", "H": "Q654", "D": "987", "C": "987"},
        {"S": "KJT", "H": "AT2", "D": "JT65", "C": "J65"},
    )
    return [d0, d1, d2, d3]


def test_manual_record_from_documentation_selects_only_balanced_15_to_17():
    """Exercise the literal published JSON, including both sides of the filter."""
    guide = Path(__file__).resolve().parents[2] / "docs" / "23_public_call_meanings.md"
    sample = guide.read_text(encoding="utf-8").split("```json\n", 1)[1].split("```", 1)[0]
    record = load_public_record_json(sample)
    report = validate_public_record(record)
    assert report.ok and report.incomplete_evidence
    assert report.missing_events == (2,)
    expr = compile_auction_constraint(record)
    imports = record["definition_imports"]
    checked = check_expr(expr, imports=imports)
    assert checked.ok and checked.result_type == "Bool"
    assert set(checked.definition_versions) == {"std::HCP@1", "std::IsBalanced@1"}

    # Complete each specified North hand with the other 39 cards.
    cases = [
        (("AK32", "Q43", "K43", "Q43"), False),  # 14
        (("AK32", "Q43", "K43", "K43"), True),   # 15
        (("AK32", "Q43", "K43", "A43"), True),   # 16
        (("AK32", "K43", "K43", "A43"), True),   # 17
        (("AK32", "A43", "K43", "A43"), False),  # 18
        (("AK6532", "Q43", "K4", "A4"), False),  # 16, 6322
    ]
    for holdings, expected in cases:
        north = dict(zip("SHDC", holdings))
        rest = [(s, r) for s in "SHDC" for r in "AKQJT98765432" if r not in north[s]]
        hands = {"N": north}
        for i, seat in enumerate("ESW"):
            cards = rest[13 * i : 13 * (i + 1)]
            hands[seat] = {s: "".join(r for suit, r in cards if suit == s) for s in "SHDC"}
        assert eval_expr(expr, Deal.from_compact(hands), imports=imports) is expected, north


def test_a1_correlated_existential_on_supplied_deals():
    d_fail, d_both, d_hearts, d_bal = _make_sample_deals()
    expr = {
        "quant": "exists",
        "var": "m",
        "domain": {"call": "std::Majors@1"},
        "body": {
            "op": "and",
            "args": [
                {"op": "ge", "left": {"call": "std::Len@1", "args": [{"lit": "N", "type": "Seat"}, {"var": "m"}]}, "right": {"lit": 5}},
                {"call": "std::HasTop3@1", "args": [{"lit": "N", "type": "Seat"}, {"var": "m"}]},
            ],
        },
    }
    assert check_expr(expr).ok is True
    assert eval_expr(expr, d_fail) is False
    assert eval_expr(expr, d_both) is True
    assert eval_expr(expr, d_hearts) is True
    assert eval_expr(expr, d_bal) is False

    # Same condition evaluated over mixed worlds -> Unknown; empty W(I) -> Conflict
    assert eval_over_worlds(expr, [d_fail, d_hearts]).verdict is Verdict.UNKNOWN
    assert eval_over_worlds(expr, []).verdict is Verdict.CONFLICT
    # Counting qualifying deals counts d_both once
    assert sum(1 for d in [d_fail, d_both, d_hearts, d_bal] if eval_expr(expr, d)) == 2


def test_a2_correlated_disjunction_not_truth_functional():
    d_fail, d_both, d_hearts, d_bal = _make_sample_deals()
    worlds = [d_hearts, d_bal]  # N has 5H in d_hearts, 3H in d_bal
    p = {"op": "ge", "left": {"call": "std::Len@1", "args": [{"lit": "N", "type": "Seat"}, {"lit": "H", "type": "Suit"}]}, "right": {"lit": 5}}
    not_p = {"op": "not", "arg": p}
    assert eval_over_worlds(p, worlds).verdict is Verdict.UNKNOWN
    assert eval_over_worlds(not_p, worlds).verdict is Verdict.UNKNOWN
    assert eval_over_worlds({"op": "or", "args": [p, not_p]}, worlds).verdict is Verdict.TRUE
    # Nonempty W(I) -> False, NOT Conflict
    assert eval_over_worlds({"op": "and", "args": [p, not_p]}, worlds).verdict is Verdict.FALSE
    assert eval_over_worlds({"op": "and", "args": [p, not_p]}, []).verdict is Verdict.CONFLICT


def test_a3_branch_local_public_var_multi_2d():
    record = {
        "schema_version": "gible.public_auction/v1",
        "table": {"dealer": "N", "vulnerability": "None"},
        "definition_imports": {
            "Majors": "std::Majors@1",
            "Len": "std::Len@1",
            "HasTop3": "std::HasTop3@1",
            "IsBalanced": "std::IsBalanced@1",
            "HCP": "std::HCP@1",
        },
        "events": [
            {
                "pos": 0,
                "seat": "N",
                "call": "2D",
                "origin": "Deliberate",
                "source": {"kind": "manual"},
                "disclosure": {
                    "alternatives": {
                        "branches": [
                            {
                                "label": "weak_2M",
                                "local_public_vars": [
                                    {"id": "v", "domain": {"call": "Majors"}}
                                ],
                                "facts": [
                                    {
                                        "scope": "SeatFact",
                                        "expr": {
                                            "op": "and",
                                            "args": [
                                                {"op": "ge", "left": {"call": "Len", "args": [{"actor": True}, {"pubvar": "v"}]}, "right": {"lit": 6}},
                                                {"call": "HasTop3", "args": [{"actor": True}, {"pubvar": "v"}]},
                                            ],
                                        },
                                    }
                                ],
                            },
                            {
                                "label": "strong_bal",
                                "facts": [
                                    {
                                        "scope": "SeatFact",
                                        "expr": {
                                            "op": "and",
                                            "args": [
                                                {"call": "IsBalanced", "args": [{"actor": True}]},
                                                {"op": "in", "left": {"call": "HCP", "args": [{"actor": True}]}, "right": {"op": "interval", "min": {"lit": 20}, "max": {"lit": 22}}},
                                            ],
                                        },
                                    }
                                ],
                            },
                        ]
                    },
                    "auction_facts": [{"frame_action": "Open", "frame_id": "multi@0"}],
                },
            }
        ],
    }
    report = validate_public_record(record)
    assert report.ok is True
    # Missing priority_context must NOT error; only informational notice
    assert any(d.code is DiagnosticCode.NO_PRIORITY_NEGATION for d in report.diagnostics)
    ast = compile_auction_constraint(record)
    d_6h = _deal(
        {"S": "32", "H": "AK5432", "D": "432", "C": "32"},
        {"S": "987", "H": "987", "D": "AKQ", "C": "AKQ4"},
        {"S": "AKQ", "H": "6", "D": "98765", "C": "9876"},
        {"S": "JT654", "H": "QJT", "D": "JT", "C": "JT5"},
    )
    assert eval_expr(ast, d_6h, imports=record["definition_imports"]) is True


def test_a4_closed_world_negative_inference_and_call_origins():
    d_55 = _deal(
        {"S": "AK543", "H": "KQ543", "D": "32", "C": "2"},
        {"S": "987", "H": "987", "D": "AKQ", "C": "AKQ3"},
        {"S": "6", "H": "6", "D": "987654", "C": "98765"},
        {"S": "QJT2", "H": "AJT2", "D": "JT", "C": "JT4"},
    )
    d_5h_only = _deal(
        {"S": "432", "H": "A5432", "D": "432", "C": "32"},
        {"S": "987", "H": "987", "D": "AKQ", "C": "AKQ4"},
        {"S": "AKQ", "H": "6", "D": "98765", "C": "9876"},
        {"S": "JT65", "H": "KQJT", "D": "JT", "C": "JT5"},
    )
    rec = {
        "schema_version": "gible.public_auction/v1",
        "table": {"dealer": "N", "vulnerability": "None"},
        "definition_imports": {"Len": "std::Len@1"},
        "decision_points": {
            "open_1m": [
                {"call": "1S", "hard_condition": {"op": "ge", "left": {"call": "Len", "args": [{"actor": True}, {"lit": "S", "type": "Suit"}]}, "right": {"lit": 5}}},
                {"call": "1H", "hard_condition": {"op": "ge", "left": {"call": "Len", "args": [{"actor": True}, {"lit": "H", "type": "Suit"}]}, "right": {"lit": 5}}},
            ]
        },
        "events": [
            {
                "pos": 0,
                "seat": "N",
                "call": "1H",
                "origin": "Deliberate",
                "source": {"kind": "manual"},
                "disclosure": {
                    "alternatives": {
                        "branches": [
                            {"facts": [{"scope": "SeatFact", "expr": {"op": "ge", "left": {"call": "Len", "args": [{"actor": True}, {"lit": "H", "type": "Suit"}]}, "right": {"lit": 5}}}]}
                        ]
                    },
                    "priority_context": {"decision_point_id": "open_1m"},
                },
            },
            {"pos": 1, "seat": "E", "call": "Pass", "origin": "NoMeaning", "source": {"kind": "manual"}},
            {"pos": 2, "seat": "S", "call": "2C", "origin": "UnknownMeaning", "source": {"kind": "manual"}},
        ],
    }
    report = validate_public_record(rec)
    assert report.ok is True
    assert report.incomplete_evidence is True
    assert report.missing_events == (2,)
    ast = compile_auction_constraint(rec)
    # Closed-world priority: choosing 1H denies 5+ spades -> excludes 5-5!
    assert eval_expr(ast, d_55, imports=rec["definition_imports"]) is False
    assert eval_expr(ast, d_5h_only, imports=rec["definition_imports"]) is True

    # OpenPass distinction: NoMeaning does NOT establish IsPassedHand; Deliberate does
    assert is_passed_hand([(Seat.N, parse_call("Pass"), Origin.NO_MEANING), (Seat.E, parse_call("1C"), Origin.DELIBERATE)], Seat.N) is False
    assert is_passed_hand([(Seat.N, parse_call("Pass"), Origin.DELIBERATE), (Seat.E, parse_call("1C"), Origin.DELIBERATE)], Seat.N) is True
    assert is_passed_hand([(Seat.N, parse_call("1C"), Origin.DELIBERATE), (Seat.E, parse_call("Pass"), Origin.DELIBERATE)], Seat.E) is False


def test_a5_static_errors_and_diagnostics():
    # Dangling variable
    dangling = {
        "op": "and",
        "args": [
            {"quant": "exists", "var": "m", "domain": {"call": "std::Majors@1"}, "body": {"op": "ge", "left": {"call": "std::Len@1", "args": [{"actor": True}, {"var": "m"}]}, "right": {"lit": 5}}},
            {"call": "std::HasTop3@1", "args": [{"actor": True}, {"var": "m"}]},
        ],
    }
    assert check_expr(dangling).diagnostics[0].code is DiagnosticCode.INVALID_EXPRESSION

    # Nested variable shadowing
    shadow = {
        "quant": "exists",
        "var": "m",
        "domain": {"call": "std::Majors@1"},
        "body": {"quant": "exists", "var": "m", "domain": {"call": "std::Majors@1"}, "body": {"lit": True}},
    }
    assert any("shadowing" in d.message for d in check_expr(shadow).diagnostics)

    # Observer leakage in public meaning
    obs = {"op": "gt", "left": {"call": "std::Len@1", "args": [{"actor": True}, {"lit": "S", "type": "Suit"}]}, "right": {"call": "std::Len@1", "args": [{"observer": True}, {"lit": "S", "type": "Suit"}]}}
    assert any("Observer" in d.message for d in check_expr(obs).diagnostics)

    # Suit-family & non-bid errors
    assert not check_expr({"call": "std::OtherMajor@1", "args": [{"lit": "C", "type": "Suit"}]}).ok
    assert not check_expr({"call": "std::OtherMajor@1", "args": [{"lit": "NT", "type": "Denom"}]}).ok
    assert not check_expr({"bid_steps": [{"lit": "Pass", "type": "Call"}, {"lit": "1C", "type": "Call"}]}).ok

    # Timeout -> SolverInconclusive (never Conflict!)
    worlds = _make_sample_deals()
    res = eval_over_worlds({"call": "std::IsBalanced@1", "args": [{"lit": "N", "type": "Seat"}]}, worlds, budget=0)
    assert res.verdict is None
    assert res.diagnostics[0].code is DiagnosticCode.SOLVER_INCONCLUSIVE

    # Forbidden hidden fields rejected in S3 record
    bad_rec = {
        "schema_version": "gible.public_auction/v1",
        "table": {"dealer": "N", "vulnerability": "None"},
        "hands": {},
        "events": [],
    }
    assert validate_public_record(bad_rec).ok is False


def test_a6_shapes_tuples_controls_and_engine_parity():
    d_fail, d_both, d_hearts, d_bal = _make_sample_deals()
    assert shape_of(d_bal, Seat.N) == (4, 3, 3, 3)
    assert unordered_shape_of(d_fail, Seat.N) == (5, 3, 3, 2)
    assert sum(distribution_of(d_bal, Suit.S)) == 13
    assert len(expand_unordered_shape((5, 3, 3, 2))) == 12

    # Joint tuple correlation preserves paired values
    pair_expr = {
        "op": "tuple",
        "items": [
            {"call": "std::Len@1", "args": [{"lit": "N", "type": "Seat"}, {"lit": "S", "type": "Suit"}]},
            {"call": "std::Len@1", "args": [{"lit": "N", "type": "Seat"}, {"lit": "H", "type": "Suit"}]},
        ],
    }
    pv = possible_values(pair_expr, [d_fail, d_hearts])
    assert pv.possible_values == frozenset({(5, 3), (3, 5)})
    assert (5, 5) not in pv.possible_values

    # Singleton K counts as honor second-round control even with include_shortness=False
    d_sk = _deal(
        {"S": "K", "H": "432", "D": "5432", "C": "65432"},
        {"S": "AQ32", "H": "AQJ", "D": "AQJ", "C": "AKQ"},
        {"S": "9876", "H": "9876", "D": "987", "C": "98"},
        {"S": "JT54", "H": "KT5", "D": "KT6", "C": "JT7"},
    )
    src_no_short = {"call": "std::SecondRoundControl@1", "args": [{"lit": "N", "type": "Seat"}, {"lit": "S", "type": "Suit"}, {"lit": False}]}
    assert eval_expr(src_no_short, d_sk) is True

    # Parity with existing engine K-R and Zar base
    n_hand = Hand.from_dict({
        "spades": d_bal.holding(Seat.N, Suit.S),
        "hearts": d_bal.holding(Seat.N, Suit.H),
        "diamonds": d_bal.holding(Seat.N, Suit.D),
        "clubs": d_bal.holding(Seat.N, Suit.C),
    })
    kr_val = eval_expr({"call": "std::KRPoints@1", "args": [{"lit": "N", "type": "Seat"}]}, d_bal)
    assert isinstance(kr_val, Fraction)
    assert float(kr_val) == pytest.approx(assess_quality(n_hand)["kr_points"])
    zar_val = eval_expr({"call": "std::ZarBasePoints@1", "args": [{"lit": "N", "type": "Seat"}]}, d_bal)
    assert zar_val == evaluate_zar(n_hand).base_points

    # Equivalence between two differently labeled manual records
    rec_a = {
        "schema_version": "gible.public_auction/v1",
        "table": {"dealer": "N", "vulnerability": "None"},
        "definition_imports": {"IsBalanced": "std::IsBalanced@1", "HCP": "std::HCP@1"},
        "events": [{"pos": 0, "seat": "N", "call": "1NT", "origin": "Deliberate", "source": {"kind": "manual"}, "disclosure": {"alternatives": {"branches": [{"label": "a", "facts": [{"scope": "SeatFact", "expr": {"op": "and", "args": [{"call": "IsBalanced", "args": [{"actor": True}]}, {"op": "in", "left": {"call": "HCP", "args": [{"actor": True}]}, "right": {"op": "interval", "min": {"lit": 15}, "max": {"lit": 17}}}]}}]}]}}}],
    }
    rec_b = json.loads(json.dumps(rec_a))
    rec_b["events"][0]["source"] = {"kind": "profile_replay"}
    branch = rec_b["events"][0]["disclosure"]["alternatives"]["branches"][0]
    branch["label"] = "different_label"
    samples = _make_sample_deals()
    eq, diffs = check_record_equivalence(rec_a, rec_b, samples)
    assert eq is True and diffs == []
    # Raising the lower limit to 17 must exclude the 16 HCP hand in D3.
    hcp_range = branch["facts"][0]["expr"]["args"][1]["right"]
    hcp_range["min"] = {"lit": 17}
    assert check_record_equivalence(rec_a, rec_b, samples) == (False, [3])

    # Recursion rejected in custom definitions
    _, cyc_diags = compile_definition_registry([
        {"ref": "local::A@1", "body": {"call": "local::B@1", "args": []}},
        {"ref": "local::B@1", "body": {"call": "local::A@1", "args": []}},
    ])
    assert any("cycle" in d.message for d in cyc_diags)
