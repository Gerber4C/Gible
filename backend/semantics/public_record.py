"""S3 PublicAuctionRecord JSON loader, validator, compiler and equivalence helper."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from .ast import Diagnostic, check_expr, eval_expr
from .std_defs import STD_DEFINITIONS, Definition
from .types import (
    SEAT_ORDER,
    Call,
    Deal,
    DiagnosticCode,
    Origin,
    Seat,
    is_legal_call,
    parse_call,
)

SCHEMA_VERSION = "gible.public_auction/v1"
FORBIDDEN_KEYS: frozenset[str] = frozenset(
    ("hands", "full_deal", "partner_hand", "chosen_branch", "observer")
)
VALID_VULNS: frozenset[str] = frozenset(("None", "NS", "EW", "Both"))
VALID_FORCING: frozenset[str] = frozenset(
    ("NonForcing", "OneRoundForcing", "GameForcing", "Signoff", "Invitational")
)


@dataclass(frozen=True)
class ValidationReport:
    ok: bool
    diagnostics: tuple[Diagnostic, ...] = ()
    incomplete_evidence: bool = False
    missing_events: tuple[int, ...] = ()
    definition_versions: tuple[str, ...] = ()
    open_passes: tuple[int, ...] = ()


def _scan_forbidden_keys(obj: Any, path: str, out: list[Diagnostic]) -> None:
    if isinstance(obj, Mapping):
        for k, v in obj.items():
            if str(k) in FORBIDDEN_KEYS:
                out.append(
                    Diagnostic(
                        DiagnosticCode.INVALID_EXPRESSION,
                        f"Forbidden private/hidden field {k!r} in PublicAuctionRecord",
                        f"{path}.{k}",
                    )
                )
            _scan_forbidden_keys(v, f"{path}.{k}", out)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _scan_forbidden_keys(item, f"{path}[{idx}]", out)


def load_public_record_json(source: str | Path) -> dict[str, Any]:
    """Load a canonical JSON PublicAuctionRecord from a path or JSON string."""
    if isinstance(source, Path):
        data = json.loads(source.read_text(encoding="utf-8"))
    else:
        raw = source.strip()
        if raw.startswith("{"):
            data = json.loads(raw)
        else:
            data = json.loads(Path(source).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("PublicAuctionRecord JSON root must be an object")
    return data


def _domain_to_type(domain: Any) -> str:
    if isinstance(domain, Mapping) and "call" in domain:
        name = str(domain["call"])
        if "Majors" in name:
            return "Major"
        if "Minors" in name:
            return "Minor"
        if "Suits" in name:
            return "Suit"
    return "Any"


def _bind_actor(expr: Mapping[str, Any], seat: Seat) -> dict[str, Any]:
    """Replace {"actor": true} with an explicit Seat literal for event-local compilation."""
    if expr.get("actor") is True:
        return {"lit": seat.value, "type": "Seat"}
    out: dict[str, Any] = {}
    for k, v in expr.items():
        if isinstance(v, Mapping):
            out[k] = _bind_actor(v, seat)
        elif isinstance(v, list):
            out[k] = [_bind_actor(item, seat) if isinstance(item, Mapping) else item for item in v]
        else:
            out[k] = v
    return out


def validate_public_record(
    record: Mapping[str, Any],
    *,
    registry: Mapping[str, Definition] | None = None,
) -> ValidationReport:
    """Validate S3 invariants, turn order, legality, origins, bindings and information boundary."""
    reg = dict(registry or STD_DEFINITIONS)
    diags: list[Diagnostic] = []
    missing_events: list[int] = []
    open_passes: list[int] = []
    used_versions: list[str] = []

    _scan_forbidden_keys(record, "$", diags)

    if record.get("schema_version") != SCHEMA_VERSION:
        diags.append(
            Diagnostic(
                DiagnosticCode.INVALID_EXPRESSION,
                f"Expected schema_version {SCHEMA_VERSION!r}, got {record.get('schema_version')!r}",
                "$.schema_version",
            )
        )

    table = record.get("table")
    dealer: Seat | None = None
    if not isinstance(table, Mapping):
        diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, "Missing table object", "$.table"))
    else:
        try:
            dealer = Seat(str(table.get("dealer", "")).upper())
        except ValueError:
            diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Invalid dealer: {table.get('dealer')!r}", "$.table.dealer"))
        vuln = table.get("vulnerability")
        if vuln not in VALID_VULNS:
            diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Invalid vulnerability: {vuln!r}", "$.table.vulnerability"))

    imports = record.get("definition_imports") or {}
    if not isinstance(imports, Mapping):
        diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, "definition_imports must be an object", "$.definition_imports"))
        imports = {}

    decision_points = record.get("decision_points") or {}
    if not isinstance(decision_points, Mapping):
        diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, "decision_points must be an object", "$.decision_points"))
        decision_points = {}

    events = record.get("events")
    if not isinstance(events, list):
        diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, "events must be a list", "$.events"))
        return ValidationReport(ok=False, diagnostics=tuple(diags))

    prefix: list[tuple[Seat, Call]] = []
    opened = False
    active_pubvars: dict[str, str] = {}
    open_frames: set[str] = set()
    closed_frames: set[str] = set()

    for idx, ev in enumerate(events):
        path = f"$.events[{idx}]"
        if not isinstance(ev, Mapping):
            diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, "Event must be an object", path))
            continue
        if ev.get("pos") != idx:
            diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Expected contiguous pos {idx}, got {ev.get('pos')!r}", f"{path}.pos"))
        try:
            seat = Seat(str(ev.get("seat", "")).upper())
        except ValueError:
            diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Invalid seat: {ev.get('seat')!r}", f"{path}.seat"))
            continue
        if dealer is not None:
            expected_seat = SEAT_ORDER[(SEAT_ORDER.index(dealer) + idx) % 4]
            if seat is not expected_seat:
                diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Expected seat {expected_seat.value} at pos {idx}, got {seat.value}", f"{path}.seat"))
        try:
            call = parse_call(ev.get("call", ""))
        except ValueError as exc:
            diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, str(exc), f"{path}.call"))
            continue
        legal, reason = is_legal_call(prefix, seat, call)
        if not legal:
            diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Illegal call {call} at pos {idx}: {reason}", f"{path}.call"))

        try:
            origin = Origin(str(ev.get("origin", "")))
        except ValueError:
            diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Invalid origin: {ev.get('origin')!r}", f"{path}.origin"))
            prefix.append((seat, call))
            if call.is_bid:
                opened = True
            continue

        if origin is Origin.NO_MEANING:
            if "disclosure" in ev and ev["disclosure"] is not None:
                diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, "NoMeaning call cannot carry disclosure", f"{path}.disclosure"))
        elif origin is Origin.UNKNOWN_MEANING:
            if "disclosure" in ev and ev["disclosure"] is not None:
                diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, "UnknownMeaning call cannot carry disclosure", f"{path}.disclosure"))
            missing_events.append(idx)
            diags.append(Diagnostic(DiagnosticCode.MISSING_MEANING, f"Call at pos {idx} has UnknownMeaning", path))
        else:
            # Deliberate
            if call.kind == "Pass" and not opened:
                open_passes.append(idx)
            disclosure = ev.get("disclosure")
            if disclosure is not None:
                if not isinstance(disclosure, Mapping):
                    diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, "disclosure must be an object", f"{path}.disclosure"))
                else:
                    # Top-level PublicVars
                    for pv in disclosure.get("public_vars", ()):
                        vid = str(pv.get("id", ""))
                        if not vid:
                            diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, "PublicVar missing id", f"{path}.disclosure.public_vars"))
                            continue
                        fid = pv.get("frame_id")
                        if fid and fid in closed_frames:
                            diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Cannot introduce PublicVar in closed frame {fid!r}", f"{path}.disclosure.public_vars"))
                        active_pubvars[vid] = _domain_to_type(pv.get("domain"))

                    # Alternatives
                    alts = disclosure.get("alternatives")
                    if isinstance(alts, Mapping):
                        for b_idx, branch in enumerate(alts.get("branches", ())):
                            bpath = f"{path}.disclosure.alternatives.branches[{b_idx}]"
                            branch_pubvars = dict(active_pubvars)
                            for pv in branch.get("local_public_vars", ()):
                                vid = str(pv.get("id", ""))
                                if vid:
                                    branch_pubvars[vid] = _domain_to_type(pv.get("domain"))
                            for f_idx, fact in enumerate(branch.get("facts", ())):
                                expr = fact.get("expr")
                                if isinstance(expr, Mapping):
                                    chk = check_expr(expr, imports=imports, registry=reg, public_vars=branch_pubvars, allow_observer=False)
                                    diags.extend(Diagnostic(d.code, d.message, f"{bpath}.facts[{f_idx}].expr") for d in chk.diagnostics)
                                    for v in chk.definition_versions:
                                        if v not in used_versions:
                                            used_versions.append(v)

                    # Priority context (optional; missing list does NOT error!)
                    pctx = disclosure.get("priority_context")
                    if pctx is None:
                        diags.append(
                            Diagnostic(
                                DiagnosticCode.NO_PRIORITY_NEGATION,
                                f"Pos {idx}: no higher-priority sibling conditions provided; no extra negative exclusion applied",
                                f"{path}.disclosure.priority_context",
                            )
                        )
                    elif isinstance(pctx, Mapping):
                        mode = pctx.get("mode", "closed_world")
                        if mode == "closed_world":
                            higher = _collect_higher_priority(pctx, decision_points, call)
                            if not higher:
                                diags.append(
                                    Diagnostic(
                                        DiagnosticCode.NO_PRIORITY_NEGATION,
                                        f"Pos {idx}: closed_world with empty higher-priority list; no extra negative exclusion applied",
                                        f"{path}.disclosure.priority_context",
                                    )
                                )
                            for h in higher:
                                hcond = h.get("hard_condition")
                                if hcond is None or h.get("origin") == Origin.UNKNOWN_MEANING.value:
                                    diags.append(
                                        Diagnostic(
                                            DiagnosticCode.PARTIAL_PRIORITY_NEGATION,
                                            f"Pos {idx}: higher-priority sibling {h.get('call')!r} lacks a known hard_condition",
                                            f"{path}.disclosure.priority_context",
                                        )
                                    )
                                elif isinstance(hcond, Mapping):
                                    chk = check_expr(hcond, imports=imports, registry=reg, public_vars=active_pubvars, allow_observer=False)
                                    diags.extend(chk.diagnostics)
                                    for v in chk.definition_versions:
                                        if v not in used_versions:
                                            used_versions.append(v)

                    # Auction facts (frame open/update/close)
                    for af in disclosure.get("auction_facts", ()):
                        if not isinstance(af, Mapping):
                            continue
                        if "forcing_status" in af and af["forcing_status"] not in VALID_FORCING:
                            diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Invalid forcing_status: {af['forcing_status']!r}", f"{path}.disclosure.auction_facts"))
                        action = af.get("frame_action")
                        fid = af.get("frame_id")
                        if action == "Open" and fid:
                            open_frames.add(str(fid))
                        elif action == "Close" and fid:
                            fid_s = str(fid)
                            open_frames.discard(fid_s)
                            closed_frames.add(fid_s)

        prefix.append((seat, call))
        if call.is_bid:
            opened = True

    hard_errors = [
        d for d in diags
        if d.code not in (
            DiagnosticCode.MISSING_MEANING,
            DiagnosticCode.NO_PRIORITY_NEGATION,
            DiagnosticCode.PARTIAL_PRIORITY_NEGATION,
        )
    ]
    return ValidationReport(
        ok=len(hard_errors) == 0,
        diagnostics=tuple(diags),
        incomplete_evidence=bool(missing_events),
        missing_events=tuple(missing_events),
        definition_versions=tuple(used_versions),
        open_passes=tuple(open_passes),
    )


def _collect_higher_priority(
    pctx: Mapping[str, Any],
    decision_points: Mapping[str, Any],
    chosen_call: Call,
) -> list[Mapping[str, Any]]:
    result: list[Mapping[str, Any]] = []
    dp_id = pctx.get("decision_point_id")
    if dp_id and dp_id in decision_points:
        ordered = decision_points[dp_id]
        if isinstance(ordered, list):
            for entry in ordered:
                if parse_call(entry.get("call", "")) == chosen_call:
                    break
                result.append(entry)
    inline = pctx.get("higher_priority_calls")
    if isinstance(inline, list):
        result.extend(inline)
    return result


def compile_auction_constraint(record: Mapping[str, Any]) -> dict[str, Any]:
    """Compile all Deliberate disclosures + closed-world negations into one joint AST formula."""
    decision_points = record.get("decision_points") or {}
    conjuncts: list[dict[str, Any]] = []

    for ev in record.get("events", ()):
        if ev.get("origin") != Origin.DELIBERATE.value:
            continue
        seat = Seat(str(ev["seat"]).upper())
        call = parse_call(ev["call"])
        disclosure = ev.get("disclosure")
        if not isinstance(disclosure, Mapping):
            continue

        # Alternatives (default inclusive OR; disjoint=true uses XOR)
        alts = disclosure.get("alternatives")
        if isinstance(alts, Mapping) and alts.get("branches"):
            branch_exprs: list[dict[str, Any]] = []
            for branch in alts["branches"]:
                facts = branch.get("facts", ())
                fact_exprs = [
                    _bind_actor(f["expr"], seat)
                    for f in facts
                    if isinstance(f.get("expr"), Mapping)
                ]
                b_body: dict[str, Any] = {"op": "and", "args": fact_exprs} if fact_exprs else {"lit": True}
                # Wrap branch-local PublicVars in existential quantifiers
                for pv in reversed(branch.get("local_public_vars", ())):
                    b_body = {
                        "quant": "exists",
                        "var": str(pv["id"]),
                        "domain": pv["domain"],
                        "body": _replace_pubvar_with_var(b_body, str(pv["id"])),
                    }
                branch_exprs.append(b_body)
            if len(branch_exprs) == 1:
                conjuncts.append(branch_exprs[0])
            else:
                op = "xor" if alts.get("disjoint") else "or"
                conjuncts.append({"op": op, "args": branch_exprs})

        # Default closed-world negation of higher-priority hard conditions
        pctx = disclosure.get("priority_context")
        if isinstance(pctx, Mapping) and pctx.get("mode", "closed_world") == "closed_world":
            for h in _collect_higher_priority(pctx, decision_points, call):
                hcond = h.get("hard_condition")
                if isinstance(hcond, Mapping) and h.get("origin") != Origin.UNKNOWN_MEANING.value:
                    conjuncts.append({"op": "not", "arg": _bind_actor(hcond, seat)})

    # Wrap top-level cross-call PublicVars around the whole conjunction
    body: dict[str, Any] = {"op": "and", "args": conjuncts} if conjuncts else {"lit": True}
    for ev in reversed(record.get("events", ())):
        disclosure = ev.get("disclosure")
        if not isinstance(disclosure, Mapping):
            continue
        for pv in reversed(disclosure.get("public_vars", ())):
            vid = str(pv["id"])
            body = {
                "quant": "exists",
                "var": vid,
                "domain": pv["domain"],
                "body": _replace_pubvar_with_var(body, vid),
            }
    return body


def _replace_pubvar_with_var(expr: Mapping[str, Any], var_id: str) -> dict[str, Any]:
    if expr.get("pubvar") == var_id:
        return {"var": var_id}
    out: dict[str, Any] = {}
    for k, v in expr.items():
        if isinstance(v, Mapping):
            out[k] = _replace_pubvar_with_var(v, var_id)
        elif isinstance(v, list):
            out[k] = [_replace_pubvar_with_var(item, var_id) if isinstance(item, Mapping) else item for item in v]
        else:
            out[k] = v
    return out


def check_record_equivalence(
    rec_a: Mapping[str, Any],
    rec_b: Mapping[str, Any],
    candidate_deals: Sequence[Deal],
    *,
    registry: Mapping[str, Definition] | None = None,
) -> tuple[bool, list[int]]:
    """Compare two PublicAuctionRecords on a finite pool of deals; return (eq, diff_indices)."""
    reg = dict(registry or STD_DEFINITIONS)
    ast_a = compile_auction_constraint(rec_a)
    ast_b = compile_auction_constraint(rec_b)
    imp_a = rec_a.get("definition_imports") or {}
    imp_b = rec_b.get("definition_imports") or {}
    diffs: list[int] = []
    for idx, deal in enumerate(candidate_deals):
        va = bool(eval_expr(ast_a, deal, imports=imp_a, registry=reg))
        vb = bool(eval_expr(ast_b, deal, imports=imp_b, registry=reg))
        if va != vb:
            diffs.append(idx)
    return len(diffs) == 0, diffs
