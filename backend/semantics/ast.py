"""S1 expression AST, static checker, complete-world and joint finite-world evaluators.

JSON-dict AST format keeps S3 records unambiguous and easy to validate:
- {"lit": value, "type"?: "Suit"|"Denom"|"Seat"|"Side"|"Call"|"Exact"|"Shape"|"UnorderedShape"}
- {"var": "m"}
- {"actor": true}
- {"observer": true}                    # rejected in public meanings
- {"pubvar": "frame:multi@0.v"}
- {"rel_seat": "PartnerOf"|"LHO"|"RHO"|"SideOf", "anchor": <expr>}
- {"call": "HasTop3" | "std::HasTop3@1", "args": [<expr>, ...]}
- {"bid_steps": [<expr>, <expr>]}
- {"op": "eq"|"ne"|"lt"|"le"|"gt"|"ge"|"in", "left": <expr>, "right": <expr>}
- {"op": "not", "arg": <expr>}
- {"op": "and"|"or"|"xor", "args": [<expr>, ...]}
- {"op": "implies"|"iff", "left": <expr>, "right": <expr>}
- {"op": "interval", "min": <expr>, "max": <expr>, "inc_min"?: true, "inc_max"?: true}
- {"op": "tuple", "items": [<expr>, ...]}
- {"op": "set", "items": [<expr>, ...]}
- {"quant": "exists"|"forall"|"unique", "var": "m", "domain": <expr>, "body": <expr>}
- {"let": "x", "value": <expr>, "body": <expr>}
- {"filter": "s", "domain": <expr>, "body": <expr>}
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Mapping, Sequence

from .std_defs import STD_DEFINITIONS, Definition
from .types import (
    ALL_SUITS,
    BLACK_SUITS,
    MAJORS,
    MINORS,
    RED_SUITS,
    Call,
    Deal,
    Denom,
    DiagnosticCode,
    Origin,
    Seat,
    Side,
    Suit,
    Verdict,
    bid_steps,
    parse_call,
    relative_seat,
    side_of,
)


@dataclass(frozen=True)
class Diagnostic:
    code: DiagnosticCode
    message: str
    path: str = "$"


@dataclass(frozen=True)
class CheckResult:
    ok: bool
    result_type: str | None = None
    diagnostics: tuple[Diagnostic, ...] = ()
    definition_versions: tuple[str, ...] = ()


@dataclass(frozen=True)
class EvalResult:
    verdict: Verdict | None = None
    possible_values: frozenset[Any] | None = None
    diagnostics: tuple[Diagnostic, ...] = ()
    definition_versions: tuple[str, ...] = ()
    incomplete_evidence: bool = False
    missing_events: tuple[int, ...] = ()


@dataclass(frozen=True)
class Interval:
    low: int | Fraction
    high: int | Fraction
    inc_low: bool = True
    inc_high: bool = True

    def __contains__(self, value: object) -> bool:
        if isinstance(value, bool) or not isinstance(value, (int, Fraction)):
            return False
        lo_ok = value >= self.low if self.inc_low else value > self.low
        hi_ok = value <= self.high if self.inc_high else value < self.high
        return lo_ok and hi_ok


def _infer_lit_type(node: Mapping[str, Any]) -> str:
    explicit = node.get("type")
    if explicit is not None:
        return str(explicit)
    val = node["lit"]
    if val is None:
        return "OptSuit"
    if isinstance(val, bool):
        return "Bool"
    if isinstance(val, int):
        return "Int"
    if isinstance(val, Fraction):
        return "Exact"
    if isinstance(val, str):
        return "Text"
    if isinstance(val, list):
        return "Tuple"
    return "Any"


def _eval_lit(node: Mapping[str, Any]) -> Any:
    val = node["lit"]
    explicit = node.get("type")
    if explicit == "Suit":
        return Suit(str(val).upper())
    if explicit == "Denom":
        return Denom(str(val).upper())
    if explicit == "Seat":
        return Seat(str(val).upper())
    if explicit == "Side":
        return Side(str(val).upper())
    if explicit == "Call":
        return parse_call(val)
    if explicit == "Exact":
        return Fraction(str(val))
    if explicit in ("Shape", "UnorderedShape", "Tuple"):
        return tuple(val)
    if explicit == "Rank":
        return str(val).upper()
    return val


def _is_major_subset_expr(expr: Mapping[str, Any], imports: Mapping[str, str], env_domains: Mapping[str, str]) -> bool:
    if "var" in expr:
        return env_domains.get(expr["var"]) == "Major"
    if "pubvar" in expr:
        return env_domains.get(f"pub:{expr['pubvar']}") == "Major"
    if "lit" in expr and expr.get("type") == "Suit":
        return Suit(str(expr["lit"]).upper()) in MAJORS
    return False


def _is_minor_subset_expr(expr: Mapping[str, Any], imports: Mapping[str, str], env_domains: Mapping[str, str]) -> bool:
    if "var" in expr:
        return env_domains.get(expr["var"]) == "Minor"
    if "pubvar" in expr:
        return env_domains.get(f"pub:{expr['pubvar']}") == "Minor"
    if "lit" in expr and expr.get("type") == "Suit":
        return Suit(str(expr["lit"]).upper()) in MINORS
    return False


def _domain_element_type(domain_expr: Mapping[str, Any], imports: Mapping[str, str], registry: Mapping[str, Definition]) -> str:
    if "call" in domain_expr:
        ref, _ = _resolve_ref(domain_expr["call"], imports, registry)
        if ref == "std::Majors@1":
            return "Major"
        if ref == "std::Minors@1":
            return "Minor"
        if ref in ("std::AllSuits@1", "std::RedSuits@1", "std::BlackSuits@1"):
            return "Suit"
        if ref == "std::Expand@1":
            return "Shape"
        if ref and ref in registry:
            rt = registry[ref].return_type
            if rt == "SuitSet":
                return "Suit"
            if rt == "ShapeSet":
                return "Shape"
            if rt == "RankSet":
                return "Rank"
    if domain_expr.get("op") == "set" and domain_expr.get("items"):
        types = {_infer_lit_type(item) if "lit" in item else "Any" for item in domain_expr["items"]}
        if len(types) == 1:
            return next(iter(types))
    return "Any"


def _resolve_ref(
    raw_ref: str,
    imports: Mapping[str, str],
    registry: Mapping[str, Definition],
) -> tuple[str | None, Diagnostic | None]:
    if "::" in raw_ref:
        if raw_ref not in registry:
            return None, Diagnostic(DiagnosticCode.MISSING_DEFINITION, f"Unknown definition: {raw_ref}")
        return raw_ref, None
    if raw_ref in imports:
        target = imports[raw_ref]
        if target not in registry:
            return None, Diagnostic(DiagnosticCode.MISSING_DEFINITION, f"Import {raw_ref!r} points to unknown definition {target!r}")
        return target, None
    matches = [ref for ref in registry if ref.split("::", 1)[1].split("@", 1)[0] == raw_ref]
    if len(matches) == 1:
        return matches[0], None
    if len(matches) > 1:
        return None, Diagnostic(DiagnosticCode.AMBIGUOUS_REF, f"Ambiguous definition reference {raw_ref!r}: {matches}")
    return None, Diagnostic(DiagnosticCode.MISSING_DEFINITION, f"Unbound definition reference: {raw_ref!r}")


def compile_definition_registry(
    custom_defs: Sequence[Mapping[str, Any]] = (),
    imports: Mapping[str, str] | None = None,
) -> tuple[dict[str, Definition], tuple[Diagnostic, ...]]:
    """Build combined std + custom registry, rejecting recursion (must be a DAG)."""
    registry = dict(STD_DEFINITIONS)
    diags: list[Diagnostic] = []
    edges: dict[str, set[str]] = {}
    import_map = dict(imports or {})

    for item in custom_defs:
        ref = str(item.get("ref", ""))
        if not ref or "::" not in ref or "@" not in ref:
            diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Custom definition ref must be namespace::name@version, got {ref!r}"))
            continue
        if ref.startswith("std::"):
            diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Cannot override standard definition namespace: {ref!r}"))
            continue
        body = item.get("body")
        if body is None:
            diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Custom definition {ref!r} missing body"))
            continue
        deps: set[str] = set()
        _collect_calls(body, import_map, deps)
        edges[ref] = deps
        registry[ref] = Definition(
            ref=ref,
            params=tuple(item.get("params", ())),
            return_type=str(item.get("return_type", "Any")),
            fn=lambda *_args: None,  # metadata placeholder for cycle checking
            mode=str(item.get("mode", "pure")),
        )

    # Detect cycles via DFS
    visiting: set[str] = set()
    visited: set[str] = set()

    def dfs(node: str) -> bool:
        if node in visiting:
            return True
        if node in visited:
            return False
        visiting.add(node)
        for nxt in edges.get(node, ()):
            if nxt in edges and dfs(nxt):
                return True
        visiting.remove(node)
        visited.add(node)
        return False

    for ref in edges:
        if dfs(ref):
            diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Recursive definition cycle involving {ref!r}"))

    return registry, tuple(diags)


def _collect_calls(expr: Any, imports: Mapping[str, str], out: set[str]) -> None:
    if not isinstance(expr, Mapping):
        return
    if "call" in expr:
        raw = str(expr["call"])
        out.add(imports.get(raw, raw))
        for arg in expr.get("args", ()):
            _collect_calls(arg, imports, out)
    for key in ("arg", "left", "right", "domain", "body", "value", "anchor", "min", "max"):
        if key in expr:
            _collect_calls(expr[key], imports, out)
    for key in ("args", "items"):
        if key in expr and isinstance(expr[key], list):
            for child in expr[key]:
                _collect_calls(child, imports, out)


def _type_compatible(actual: str, expected: str) -> bool:
    if actual == "Any" or expected == "Any":
        return True
    base = expected.rstrip("?")
    if actual == base:
        return True
    if base == "Suit" and actual in ("Major", "Minor"):
        return True
    if base in ("Major", "Minor") and actual == base:
        return True
    if base == "OptSuit" and actual in ("Suit", "Major", "Minor", "OptSuit"):
        return True
    if base == "Exact" and actual in ("Int", "Exact"):
        return True
    if base == "Numeric" and actual in ("Int", "Exact"):
        return True
    if base == "SuitSet" and actual == "SuitSet":
        return True
    if base == "Shape" and actual == "Shape":
        return True
    if base == "UnorderedShape" and actual == "UnorderedShape":
        return True
    return False


def check_expr(
    expr: Mapping[str, Any],
    *,
    imports: Mapping[str, str] | None = None,
    registry: Mapping[str, Definition] | None = None,
    public_vars: Mapping[str, str] | None = None,
    allow_observer: bool = False,
) -> CheckResult:
    """Statically validate types, scope, shadowing, observer leakage and definition refs."""
    import_map = dict(imports or {})
    reg = dict(registry or STD_DEFINITIONS)
    pub_types: dict[str, str] = dict(public_vars or {})
    diags: list[Diagnostic] = []
    used_versions: list[str] = []

    def visit(node: Any, env: dict[str, str], path: str) -> str:
        if not isinstance(node, Mapping):
            diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Expression node must be an object, got {type(node).__name__}", path))
            return "Any"

        if "lit" in node:
            return _infer_lit_type(node)

        if node.get("actor") is True:
            return "Seat"

        if node.get("observer") is True:
            if not allow_observer:
                diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, "Observer reference forbidden inside public call meaning", path))
            return "Seat"

        if "quant" in node:
            kind = str(node["quant"])
            if kind not in ("exists", "forall", "unique"):
                diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Unknown quantifier {kind!r}", path))
            vname = str(node.get("var", ""))
            if not vname:
                diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, "Quantifier missing variable name", path))
            elif vname in env:
                diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Variable shadowing forbidden: {vname!r}", path))
            visit(node.get("domain"), env, f"{path}.domain")
            elem_t = _domain_element_type(node["domain"], import_map, reg) if isinstance(node.get("domain"), Mapping) else "Any"
            inner_env = {**env, vname: elem_t}
            bt = visit(node.get("body"), inner_env, f"{path}.body")
            if bt not in ("Bool", "Any"):
                diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Quantifier body must be Bool, got {bt}", path))
            return "Bool"

        if "let" in node:
            vname = str(node["let"])
            if vname in env:
                diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Variable shadowing forbidden: {vname!r}", path))
            vt = visit(node.get("value"), env, f"{path}.value")
            return visit(node.get("body"), {**env, vname: vt}, f"{path}.body")

        if "filter" in node:
            vname = str(node["filter"])
            if vname in env:
                diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Variable shadowing forbidden: {vname!r}", path))
            visit(node.get("domain"), env, f"{path}.domain")
            elem_t = _domain_element_type(node["domain"], import_map, reg) if isinstance(node.get("domain"), Mapping) else "Any"
            bt = visit(node.get("body"), {**env, vname: elem_t}, f"{path}.body")
            if bt not in ("Bool", "Any"):
                diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Filter body must be Bool, got {bt}", path))
            return "ShapeSet" if elem_t == "Shape" else "Set"

        if "var" in node:
            name = str(node["var"])
            if name not in env:
                diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Unbound or dangling variable {name!r}", path))
                return "Any"
            return env[name]

        if "pubvar" in node:
            vid = str(node["pubvar"])
            if vid not in pub_types:
                diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Unbound PublicVar {vid!r}", path))
                return "Any"
            return pub_types[vid]

        if "rel_seat" in node:
            rel = str(node["rel_seat"])
            anchor_t = visit(node.get("anchor"), env, f"{path}.anchor")
            if not _type_compatible(anchor_t, "Seat"):
                diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Relative seat anchor must be Seat, got {anchor_t}", path))
            if rel == "SideOf":
                return "Side"
            if rel in ("PartnerOf", "LHO", "RHO"):
                return "Seat"
            diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Unknown relative seat operator {rel!r}", path))
            return "Any"

        if "bid_steps" in node:
            pair = node["bid_steps"]
            if not isinstance(pair, list) or len(pair) != 2:
                diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, "bid_steps requires exactly 2 arguments", path))
                return "Int"
            for i, arg in enumerate(pair):
                at = visit(arg, env, f"{path}.bid_steps[{i}]")
                if not _type_compatible(at, "Call"):
                    diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"bid_steps argument must be Call, got {at}", path))
                elif "lit" in arg:
                    try:
                        c = parse_call(arg["lit"])
                        if not c.is_bid:
                            diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Non-bid call {c} cannot participate in bid_steps", path))
                    except ValueError as exc:
                        diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, str(exc), path))
            return "Int"

        if "call" in node:
            raw_ref = str(node["call"])
            ref, err = _resolve_ref(raw_ref, import_map, reg)
            if err is not None:
                diags.append(Diagnostic(err.code, err.message, path))
                return "Any"
            assert ref is not None
            if ref not in used_versions:
                used_versions.append(ref)
            defn = reg[ref]
            args = list(node.get("args", ()))
            required_arity = sum(1 for p in defn.params if not p.endswith("?"))
            max_arity = len(defn.params)
            if not (required_arity <= len(args) <= max_arity):
                diags.append(
                    Diagnostic(
                        DiagnosticCode.INVALID_EXPRESSION,
                        f"{ref} expects {required_arity}..{max_arity} args, got {len(args)}",
                        path,
                    )
                )
            dom_env = {**env, **{f"pub:{k}": v for k, v in pub_types.items()}}
            for i, arg in enumerate(args):
                at = visit(arg, env, f"{path}.args[{i}]")
                if i >= max_arity:
                    continue
                expected = defn.params[i]
                base_expected = expected.rstrip("?")
                if base_expected in ("Major", "Minor"):
                    if at == "Denom":
                        diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"{ref} expects a {base_expected} suit, not Denom", path))
                    elif base_expected == "Major" and not _is_major_subset_expr(arg, import_map, dom_env):
                        diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"{ref} requires a Major suit", path))
                    elif base_expected == "Minor" and not _is_minor_subset_expr(arg, import_map, dom_env):
                        diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"{ref} requires a Minor suit", path))
                elif not _type_compatible(at, expected):
                    diags.append(
                        Diagnostic(
                            DiagnosticCode.INVALID_EXPRESSION,
                            f"{ref} arg {i} expects {base_expected}, got {at}",
                            path,
                        )
                    )
            return defn.return_type

        op = node.get("op")
        if op == "not":
            at = visit(node.get("arg"), env, f"{path}.arg")
            if at not in ("Bool", "Any"):
                diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"not expects Bool, got {at}", path))
            return "Bool"
        if op in ("and", "or", "xor"):
            args = node.get("args", ())
            if not isinstance(args, list):
                diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"{op} args must be a list", path))
                return "Bool"
            for i, arg in enumerate(args):
                at = visit(arg, env, f"{path}.args[{i}]")
                if at not in ("Bool", "Any"):
                    diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"{op} expects Bool, got {at}", path))
            return "Bool"
        if op in ("implies", "iff"):
            lt = visit(node.get("left"), env, f"{path}.left")
            rt = visit(node.get("right"), env, f"{path}.right")
            if lt not in ("Bool", "Any") or rt not in ("Bool", "Any"):
                diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"{op} expects Bool operands", path))
            return "Bool"
        if op in ("eq", "ne", "lt", "le", "gt", "ge", "in"):
            visit(node.get("left"), env, f"{path}.left")
            visit(node.get("right"), env, f"{path}.right")
            return "Bool"
        if op == "interval":
            visit(node.get("min"), env, f"{path}.min")
            visit(node.get("max"), env, f"{path}.max")
            return "Interval"
        if op == "tuple":
            for i, item in enumerate(node.get("items", ())):
                visit(item, env, f"{path}.items[{i}]")
            return "Tuple"
        if op == "set":
            for i, item in enumerate(node.get("items", ())):
                visit(item, env, f"{path}.items[{i}]")
            return "Set"

        diags.append(Diagnostic(DiagnosticCode.INVALID_EXPRESSION, f"Unsupported expression node keys: {sorted(node.keys())}", path))
        return "Any"

    rtype = visit(expr, {}, "$")
    return CheckResult(
        ok=len(diags) == 0,
        result_type=rtype if not diags else None,
        diagnostics=tuple(diags),
        definition_versions=tuple(used_versions),
    )


def eval_expr(
    expr: Mapping[str, Any],
    deal: Deal,
    *,
    actor: Seat = Seat.N,
    imports: Mapping[str, str] | None = None,
    registry: Mapping[str, Definition] | None = None,
    env: Mapping[str, Any] | None = None,
    public_var_env: Mapping[str, Any] | None = None,
) -> Any:
    """Evaluate a validated expression on one complete world (Deal)."""
    import_map = dict(imports or {})
    reg = dict(registry or STD_DEFINITIONS)
    local_env = dict(env or {})
    pub_env = dict(public_var_env or {})

    if "lit" in expr:
        return _eval_lit(expr)
    if expr.get("actor") is True:
        return actor
    if expr.get("observer") is True:
        raise ValueError("Observer reference cannot be evaluated in a public call meaning")
    if "quant" in expr:
        kind = expr["quant"]
        vname = expr["var"]
        domain = eval_expr(expr["domain"], deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env)
        hits = 0
        for item in domain:
            ok = bool(eval_expr(expr["body"], deal, actor=actor, imports=import_map, registry=reg, env={**local_env, vname: item}, public_var_env=pub_env))
            if ok:
                hits += 1
        if kind == "exists":
            return hits >= 1
        if kind == "forall":
            return hits == len(domain)
        if kind == "unique":
            return hits == 1
        raise ValueError(f"Unknown quantifier: {kind}")
    if "let" in expr:
        vname = expr["let"]
        val = eval_expr(expr["value"], deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env)
        return eval_expr(expr["body"], deal, actor=actor, imports=import_map, registry=reg, env={**local_env, vname: val}, public_var_env=pub_env)
    if "filter" in expr:
        vname = expr["filter"]
        domain = eval_expr(expr["domain"], deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env)
        return frozenset(
            item
            for item in domain
            if eval_expr(expr["body"], deal, actor=actor, imports=import_map, registry=reg, env={**local_env, vname: item}, public_var_env=pub_env)
        )
    if "var" in expr:
        return local_env[expr["var"]]
    if "pubvar" in expr:
        return pub_env[expr["pubvar"]]
    if "rel_seat" in expr:
        anchor = eval_expr(expr["anchor"], deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env)
        rel = expr["rel_seat"]
        if rel == "SideOf":
            return side_of(anchor)
        return relative_seat(anchor, rel)
    if "bid_steps" in expr:
        a = eval_expr(expr["bid_steps"][0], deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env)
        b = eval_expr(expr["bid_steps"][1], deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env)
        return bid_steps(a, b)
    if "call" in expr:
        ref, err = _resolve_ref(expr["call"], import_map, reg)
        if err is not None or ref is None:
            raise ValueError(err.message if err else f"Unknown definition: {expr['call']}")
        defn = reg[ref]
        args = [
            eval_expr(a, deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env)
            for a in expr.get("args", ())
        ]
        return defn.fn(deal, *args)

    op = expr.get("op")
    if op == "not":
        return not bool(eval_expr(expr["arg"], deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env))
    if op == "and":
        return all(bool(eval_expr(a, deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env)) for a in expr["args"])
    if op == "or":
        return any(bool(eval_expr(a, deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env)) for a in expr["args"])
    if op == "xor":
        return sum(1 for a in expr["args"] if bool(eval_expr(a, deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env))) == 1
    if op == "implies":
        return (not bool(eval_expr(expr["left"], deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env))) or bool(
            eval_expr(expr["right"], deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env)
        )
    if op == "iff":
        return bool(eval_expr(expr["left"], deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env)) == bool(
            eval_expr(expr["right"], deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env)
        )
    if op in ("eq", "ne", "lt", "le", "gt", "ge", "in"):
        lv = eval_expr(expr["left"], deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env)
        rv = eval_expr(expr["right"], deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env)
        if op == "eq":
            return lv == rv
        if op == "ne":
            return lv != rv
        if op == "lt":
            return lv < rv
        if op == "le":
            return lv <= rv
        if op == "gt":
            return lv > rv
        if op == "ge":
            return lv >= rv
        return lv in rv
    if op == "interval":
        lo = eval_expr(expr["min"], deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env)
        hi = eval_expr(expr["max"], deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env)
        return Interval(lo, hi, bool(expr.get("inc_min", True)), bool(expr.get("inc_max", True)))
    if op == "tuple":
        return tuple(eval_expr(i, deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env) for i in expr["items"])
    if op == "set":
        return frozenset(eval_expr(i, deal, actor=actor, imports=import_map, registry=reg, env=local_env, public_var_env=pub_env) for i in expr["items"])

    raise ValueError(f"Unsupported expression node: {expr!r}")


def eval_over_worlds(
    expr: Mapping[str, Any],
    worlds: Sequence[Deal],
    *,
    actor: Seat = Seat.N,
    imports: Mapping[str, str] | None = None,
    registry: Mapping[str, Definition] | None = None,
    budget: int | None = None,
    incomplete_evidence: bool = False,
    missing_events: Sequence[int] = (),
) -> EvalResult:
    """Evaluate Boolean condition jointly across the exact compatible world set W(I)."""
    chk = check_expr(expr, imports=imports, registry=registry)
    if not chk.ok:
        return EvalResult(
            diagnostics=chk.diagnostics,
            definition_versions=chk.definition_versions,
            incomplete_evidence=incomplete_evidence,
            missing_events=tuple(missing_events),
        )
    if not worlds:
        return EvalResult(
            verdict=Verdict.CONFLICT,
            definition_versions=chk.definition_versions,
            incomplete_evidence=incomplete_evidence,
            missing_events=tuple(missing_events),
        )
    saw_true = False
    saw_false = False
    for idx, deal in enumerate(worlds):
        if budget is not None and idx >= budget:
            return EvalResult(
                verdict=None,
                diagnostics=(Diagnostic(DiagnosticCode.SOLVER_INCONCLUSIVE, f"Budget {budget} exhausted before deciding expression"),),
                definition_versions=chk.definition_versions,
                incomplete_evidence=incomplete_evidence,
                missing_events=tuple(missing_events),
            )
        if eval_expr(expr, deal, actor=actor, imports=imports, registry=registry):
            saw_true = True
        else:
            saw_false = True
        if saw_true and saw_false:
            return EvalResult(
                verdict=Verdict.UNKNOWN,
                definition_versions=chk.definition_versions,
                incomplete_evidence=incomplete_evidence,
                missing_events=tuple(missing_events),
            )
    return EvalResult(
        verdict=Verdict.TRUE if saw_true else Verdict.FALSE,
        definition_versions=chk.definition_versions,
        incomplete_evidence=incomplete_evidence,
        missing_events=tuple(missing_events),
    )


def possible_values(
    expr: Mapping[str, Any],
    worlds: Sequence[Deal],
    *,
    actor: Seat = Seat.N,
    imports: Mapping[str, str] | None = None,
    registry: Mapping[str, Definition] | None = None,
    budget: int | None = None,
) -> EvalResult:
    """Compute PossibleValues(expr, W), preserving tuple correlations."""
    chk = check_expr(expr, imports=imports, registry=registry)
    if not chk.ok:
        return EvalResult(diagnostics=chk.diagnostics, definition_versions=chk.definition_versions)
    vals: set[Any] = set()
    for idx, deal in enumerate(worlds):
        if budget is not None and idx >= budget:
            return EvalResult(
                diagnostics=(Diagnostic(DiagnosticCode.SOLVER_INCONCLUSIVE, f"Budget {budget} exhausted"),),
                definition_versions=chk.definition_versions,
            )
        vals.add(eval_expr(expr, deal, actor=actor, imports=imports, registry=registry))
    return EvalResult(possible_values=frozenset(vals), definition_versions=chk.definition_versions)
