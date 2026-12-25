"""Derive constraints on unseen hands from authored, publicly visible calls.

The evidence is declared in a call's public meaning.  Historical replay picks
that meaning without using a hidden hand; evaluators then run on *sampled*
hypothetical hands.  Neither the actual other hands nor client-supplied meaning
objects enter this module.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any, Mapping

from .auction import Auction
from .candidate_generation import call_for_call_specification
from .hand_quality import assess_quality
from .matcher import matches_context
from .model import PartnershipProfile
from .replay import (_condition_passes, _public_condition_passes,
                     active_environment_for, replay_auction)
from .trace import AuctionTrace


_ALLOWED_EVALUATORS = frozenset({
    'opening_assessment', 'texas_H_public', 'texas_S_public',
    'unprotected_kq_count',
})

# The call promises exactly what its own `applies` rule tests. The rule stays
# the single source: changing it changes the evidence.
AUTHORED_RULE = 'authored_rule'


@dataclass(frozen=True)
class _Promise:
    seat: str
    label: str
    evaluator: Any
    expected: Mapping[str, Any]

    def accepts(self, hand: Any) -> bool:
        ctx = SimpleNamespace(hand=hand, hand_quality=assess_quality(hand))
        result = self.evaluator(ctx)
        if 'truth_key' in self.expected:
            if not isinstance(result, Mapping):
                raise ValueError(f'{self.label} did not return a mapping')
            result = result[self.expected['truth_key']]
        if 'equals' in self.expected and result != self.expected['equals']:
            return False
        if 'min' in self.expected and result < self.expected['min']:
            return False
        if 'max' in self.expected and result > self.expected['max']:
            return False
        return True


@dataclass(frozen=True)
class _RulePromise:
    """The hand satisfies at least one authored rule for the call it made."""

    seat: str
    label: str
    specifications: tuple[Any, ...]
    auction: Auction
    trace: AuctionTrace
    environment: Mapping[str, Any]

    def accepts(self, hand: Any) -> bool:
        return any(_condition_passes(item.applicability, self.auction, hand,
                                     self.trace, dict(self.environment))
                   for item in self.specifications)


@dataclass(frozen=True)
class PublicEvidence:
    constraints: dict[str, dict[str, Any]]
    promises: tuple[_Promise | _RulePromise, ...]

    @property
    def labels(self) -> tuple[str, ...]:
        return tuple(item.label for item in self.promises)

    def accepts(self, deal: Mapping[str, Any]) -> bool:
        return all(item.accepts(deal[item.seat]) for item in self.promises)


def _merge_bounds(target: dict[str, Any], added: Mapping[str, Any]) -> None:
    for key, value in added.items():
        if key in ('min_hcp', 'max_hcp'):
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f'invalid public {key}')
            previous = target.get(key)
            target[key] = (max if key.startswith('min') else min)(previous, value) if previous is not None else value
        elif key in ('min_lengths', 'max_lengths') and isinstance(value, Mapping):
            existing = target.setdefault(key, {})
            for suit, length in value.items():
                if suit not in 'SHDC' or isinstance(length, bool) or not isinstance(length, int):
                    raise ValueError(f'invalid public {key}')
                previous = existing.get(suit)
                existing[suit] = (max if key.startswith('min') else min)(previous, length) if previous is not None else length
        else:
            raise ValueError(f'unsupported public bound: {key}')


def _loosest_bounds(items: list[Mapping[str, Any]]) -> dict[str, Any]:
    """Bounds that hold whichever of several alternative rules was used."""
    result: dict[str, Any] = {}
    for key in set.intersection(*(set(item) for item in items)):
        values = [item[key] for item in items]
        loosest = min if key.startswith('min') else max
        if all(isinstance(value, Mapping) for value in values):
            shared = set.intersection(*(set(value) for value in values))
            if shared:
                result[key] = {suit: loosest(value[suit] for value in values)
                               for suit in shared}
        else:
            result[key] = loosest(values)
    return result


def _declares_rule(specification) -> bool:
    declaration = specification.meaning.to_dict().get('public_evidence')
    return (isinstance(declaration, Mapping)
            and declaration.get('evaluator') == AUTHORED_RULE)


def _authored_alternatives(specifications, auction, call, trace, environment):
    """Every authored rule that could have produced this public call."""
    return [item for item in specifications
            if call_for_call_specification(item, auction, trace) == call
            and _public_condition_passes(item.requires, auction, trace, environment)]


def _rule_evidence(profile, auction, index):
    """Return ``(bounds, promise)`` when all alternative rules declare theirs.

    ``None`` means at least one possible rule has no declared evidence, so a
    hand using it would be wrongly excluded by the others.
    """
    prior = Auction(calls=auction.calls[:index], dealer=auction.dealer,
                    vulnerability=auction.vulnerability)
    specifications = [item for item in profile.call_specifications
                      if item.has_meaning and not item.default_policy
                      and item.call in (None, auction.calls[index])
                      and matches_context(item.context, prior)
                      and not item.meaning.to_dict().get('historical_only')]
    if not any(_declares_rule(item) for item in specifications):
        return None  # Avoid replaying the prefix for an opponent's Pass.
    trace = replay_auction(profile, prior)
    environment = active_environment_for(profile, None, prior)
    specifications = _authored_alternatives(specifications, prior,
                                            auction.calls[index], trace, environment)
    if not specifications or not all(_declares_rule(item) for item in specifications):
        return None
    seat = auction.actor_at(index)
    return (_loosest_bounds([item.meaning.to_dict()['public_evidence'].get('bounds', {})
                             for item in specifications]),
            _RulePromise(seat, AUTHORED_RULE, tuple(specifications), prior,
                         trace, environment))


def derive_public_evidence(profile: PartnershipProfile, auction: Auction) -> PublicEvidence:
    """Replay an auction and collect machine-readable public hand promises.

    Undefined/ambiguous non-Pass calls are refused.  A broad sample that silently
    ignores a known convention would misstate the chance of making a contract.
    """
    trace = replay_auction(profile, auction)
    if trace.diagnostics:
        raise ValueError('Auction lacks an unambiguous public meaning: ' + '; '.join(trace.diagnostics))
    evaluators = {item.id: item.definition for item in profile.named_evaluators
                  if item.evaluator_type == 'python_function'}
    constraints: dict[str, dict[str, Any]] = {}
    promises: list[_Promise] = []
    entries = {entry['index']: entry for entry in trace.applied_meanings}
    for index, call in enumerate(auction.calls):
        # Replay omits an ordinary signoff Pass, which can still limit a hand.
        entry = entries.get(index)
        if entry is None and call != 'P':
            continue
        declaration = entry and entry['public_meaning'].get('public_evidence')
        if call == 'P' or (isinstance(declaration, Mapping)
                           and declaration.get('evaluator') == AUTHORED_RULE):
            rule = _rule_evidence(profile, auction, index)
            if rule is not None:
                bounds, promise = rule
                _merge_bounds(constraints.setdefault(promise.seat, {}), bounds)
                promises.append(promise)
                continue
            if call != 'P':
                raise ValueError(f"No sampling evidence for every meaning of {call} at auction position {index + 1}")
        if declaration is None:
            if entry is None:
                continue
            if entry['call'] != 'P':
                raise ValueError(f"No sampling evidence for public call {entry['call']} at auction position {entry['index'] + 1}")
            continue
        if not isinstance(declaration, Mapping):
            raise ValueError('public_evidence must be a mapping')
        label = declaration.get('evaluator')
        if label not in _ALLOWED_EVALUATORS or label not in evaluators or not callable(evaluators[label]):
            raise ValueError(f'unsupported public evaluator: {label}')
        seat = entry['seat']
        _merge_bounds(constraints.setdefault(seat, {}), declaration.get('bounds', {}))
        checks = {key: declaration[key] for key in ('truth_key', 'equals', 'min', 'max')
                  if key in declaration}
        if not checks:
            raise ValueError(f'public evaluator {label} has no acceptance condition')
        promises.append(_Promise(seat, label, evaluators[label], checks))
    return PublicEvidence(constraints, tuple(promises))
