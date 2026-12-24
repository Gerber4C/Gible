# Axiom Layer

> English translation. The Chinese original is preserved unchanged in
> [originals/docs/11_axioms.md](originals/docs/11_axioms.md).

Project-wide simulation qualifying line: a small slam needs a completion rate of at least 50%, a grand slam at least 2/3. This is the minimum line for judging whether
slam may still be pursued; each system may add stricter control and expected-score conditions.
A quantitative 5NT invites 7NT, not 6NT. When a suggested signoff shows a misfit for the suit shown,
it must not be read as evidence that the bidder is at the bottom of their point range.

Axioms filter candidates before Policy and check again after Policy returns. Ordinary candidates, system default calls and engine fallbacks are all constrained. When there is no compliant candidate, the engine returns `call: null` and does not fabricate a Pass.

## Call tags

Declared in BSL through `call.meaning.axiom_tags`. Allowed values:

`forcing`, `game_forcing`, `invite`, `invite_plus`, `invite_minus`, `accept`, `reject`, `signoff`.

These tags are **optional**. They state that a call really does carry the corresponding meaning; the axioms do not require every call
to be labelled invitational, game forcing, signoff and so on. An ordinary opening bid, for example, needs none of these tags, and a Jacoby
transfer need not pretend to be an invitation to pass the strength check. An untagged intermediate call other than Pass may continue the auction as the system
defines; once the system explicitly assigns a tag, the axioms verify that its meaning is compatible with the current
obligations. Being untagged does not itself make a call forcing, nor does it write continuations on the system's behalf.

The existing `call_act_types` values `forcing`, `game_forcing`, `invitation`, `invitational` and `signoff` are also supported; `final_placement` is treated as a signoff. The two forms of expression together make up the semantics; acceptance or rejection is never guessed from an action name.

```python
call.meaning.axiom_tags = ['accept', 'signoff']
call.meaning.nature = ['natural']
call.meaning.hcp_range = [12, 14]
```

A Pass tagged as forcing, game forcing or invitational requires that the right-hand opponent has just made a call other than Pass. Such a definition after an opponent's Pass reports `PASS_SEMANTICS`. Exact auctions can be checked at load time; wildcard auctions are checked when the candidate becomes active.

## The six implemented axioms

1. **Forcing**: when the forcing obligation from partner's last turn has not yet been met and the right-hand opponent passes, you may not Pass. When the right-hand opponent does not pass, the current obligation is reinterpreted and a meaningful Pass is allowed. Historical replay retains the meaning, actor, position and effects of such a Pass.
2. **Game forcing**: our side's game force lasts until our side reaches a natural game contract or meets an explicit 4m exception. Neither an opponents' game nor an artificial 3NT releases our obligation. A Pass is prohibited if, after a further opponent Pass, partner would have no chance to speak; non-Pass candidates that end the auction below game are also excluded.
3. **Reaching game**: when your own HCP plus the lower bound partner has publicly promised reaches the threshold, a terminating Pass or a call that explicitly stops below game is excluded; natural games, forcing/asking/slam-exploring calls, and non-Pass intermediate calls that make no strength commitment may continue. An intermediate call may not claim to be forcing merely on the strength of this permission.
4. **Invitation**: when guaranteed strength is 1–2 points short of the threshold and partner's upper bound can make up the difference, a call explicitly tagged as an invitation may initiate one; intermediate calls that make no strength commitment are not rejected for that reason. Answering partner's invitation/invitation-plus remains an explicit obligation: judge by the range you have already shown. With a width of 1, accept at the upper bound; with a width of 2, accept with a good middle value or the upper bound; with a width of at least 3, accept from lower bound +2 upward. The answer must carry the corresponding accept or reject meaning; an acceptance may not stop below game, and a public acceptance establishes a commitment to reach game later.
5. **Signoff**: when your own HCP plus partner's upper bound still falls short of game, a call explicitly tagged as an invitation is rejected; invitation-minus, signoff, or non-Pass intermediate calls that make no strength commitment may continue. If a system call declares verifiable alternative strength evidence (currently K–R plus the adopted partner minimum) and really does reach the game threshold for that suit, the axiom also allows its game-forcing route; this is for freak hands such as 6–5, so that the raw-HCP signoff judgement is not mistaken for an absolute conclusion. Existing obligations to answer are handled first; a signoff cannot override forcing/game forcing. Not triggering an invitation does not mean the hand is necessarily short of game.
6. **Point quality**: uses the K–R algorithm described below. Quality affects the judgement of the middle value when the width is 2, and is not added directly to HCP.

A pending answer to partner's invitation takes priority over initiating a new invitation. Answers to asks/relays are not replaced by the generic game, invitation or signoff classification. Invitations to slam do not use the game-invitation formula for now.

## Proposed seventh: the trump-agreement axiom

Trump agreement belongs alongside the first six, but its generic part is the **public state and the order of its transitions**,
not the imposition of a particular call's meaning on every system. The states are:

- **Unset**: no trump suit is awaiting confirmation or has been confirmed.
- **Provisional**: publicly records the suit awaiting confirmation and the call that established it; waits for partner's next call.
- **Agreed**: publicly records the single confirmed trump suit.

Trump agreement records the suit that later conventions such as asks and cue-bids refer to; it does **not mean the final contract must be in
that suit**. After agreeing a minor, our side may choose 3NT or continue a natural search for a major; unless the system
explicitly provides a call that changes the agreement state, such exploration does not by itself clear the agreed minor. For auctions in which slam is no
longer possible, Daqiush does not require the agreement state to be derived for now; whether slam is still possible is judged
from the public meanings of the calls, never by reading the actual cards of the two hands to backfill the state.

**Closing out and trump agreement are handled separately**: only when the system has no available continuation and the final contract must be chosen in one step
is the agreed suit used as a basis for the closing decision. The final contract may be in that suit
or in NT; the agreement state does not itself authorise ending exploration early, nor does it automatically generate the
lowest legal call in that suit. Closing candidates must still satisfy the other axioms and the system's agreements for that auction.
For Daqiush, the closing suit/NT and level are left to deal-simulation comparison; while simulation is unavailable,
a missing continuation rule blocks explicitly rather than substituting "the lowest legal bid in the agreed suit" for the final contract.

In the provisional state, if the system explicitly marks partner's next call as "keeps provisional", the state continues;
if it is explicitly marked "overrides", the new state declared by that call is applied (the system may specify unset,
provisional in another suit, or agreed); otherwise the state **slides into agreed by default**.
When the meaning of that same call is interpreted, the agreed state is already in force. For example, any 4NT / four-level new-suit privileges the system grants
in the agreed state apply immediately. The engine must first identify whether the call itself explicitly
"keeps/overrides", and only then apply the default agreement and interpret the call; a 4NT that explicitly overrides must not
first be misread as an ace ask. With no opposing interference, if partner's next call is Pass, the auction ends
and there is no later call to interpret. If partner passes after an opponent's overcall and the system has not
explicitly marked that Pass as keeping or overriding, the default rule still moves provisional to agreed;
the auction is not necessarily over at that point, and later calls are interpreted with agreed-trump privileges.

Which bidding privileges are gained on entering the agreed state is **defined by the system itself**. Daqiush provisionally sets
4NT as asking for aces with that trump suit, and four-level new suits as cue-bids in principle; explicit natural-call
exceptions in the system take precedence and cannot be overridden merely on the basis of "trumps agreed + new suit". Other systems do not automatically inherit
these two rules.
The system must explicitly mark the calls that establish provisional/agreed trumps, keep them or override them, and declare the meanings and exceptions
after agreement; Policy may not rewrite these semantics on the fly. The axiom is responsible for transitions, order of interpretation
and semantic consistency. It does not infer trumps from the appearance of a call or partner's real hand, and does not
create candidate calls on the system's behalf.

The existing engine already has a public `agreed_suit` state read by the first six axioms; recording of the three states
and the default transition are implemented by `trump_state`, but Daqiush has declared only some of the confirmed auctions;
full semantic-consistency checking of the system still needs to be completed.

The six Daqiush Jacoby single-jump splinter paths already write
`agreed_suit` directly under explicit agreements, and the later 4NT reads the same major. This is a local instance of
"direct agreement"; the system calls that create a provisional state are still to be listed. Which specific Daqiush
calls establish provisional trumps awaits a later list from the system author.

## Eighth: the purpose axiom

When making a call, the initiator should record a **private purpose** and the foreseeable branches of partner's answers;
after partner answers normally, the recorded branch is executed, and Policy may not be used again at that moment to
choose a different goal. The purpose belongs to the seat that initiated the call and does not become part of partner's public commitments;
it is written to that seat's `private_memory.purposes` only when the initiating call is selected,
recording the position of the call, the target trump suit and any necessary private hand facts. Public historical replay does not
infer the initiator's purpose from partner's actual hand. If an opponent makes a call other than Pass after the purpose was initiated, the original purpose is marked
`disrupted` and handed back to the system for competitive bidding; if there is no competitive rule, the auction blocks explicitly.

First executable branches:

- If Daqiush South African Texas was chosen at initiation as "play 4M only": when opener bids
  4M directly, responder passes; when opener bids 4M−1, responder signs off in 4M. The K–R
  route boundary for this purpose uses the adjustable initial values and positive/negative example hands confirmed by the system author; the
  "33 combined raw HCP for a balanced 6NT" must not be applied to major-suit slams. Hands already classified as 17+ HCP
  6-3-2-2 instead take the "bid slam if there are enough keycards" route: no game-signoff plan is stored at initiation,
  and keycards are asked for directly after either Texas answer. Other Texas continuations not yet classified
  remain blocked.
- Only when 4NT **asks for keycards in the agreed suit** and is actually selected by the initiator,
  and the call's meaning explicitly specifies the trump suit, is the asking purpose recorded automatically. Ordinary 1430 answers are combined by public meaning with the initiator's own five-keycard
  count: missing at least two, try to sign off in five of the trump suit; missing none, bid six; missing one,
  the trump Q is also required. If the Q is unknown and can still be asked for below five of the trump suit, the system-defined
  Q-asking continuation must be used (currently undefined, so it blocks explicitly); if there is not enough room, assume by the author's rule that
  the Q is not missing and bid six. If the answer count cannot be disambiguated, the signoff is illegal, or the answer has no public meaning,
  the auction blocks. Quantitative invitations, minor choice-of-game and other 4NT bids do not create this purpose.

The definite continuation produced by the purpose axiom must still pass call-legality and the other axiom checks;
after execution the purpose is marked `completed`. Route choices of the kind "play 4M only / bid 6M as long as the keycards are suitable"
are not currently fabricated for slam simulation that has not been implemented.
If the system marks a natural contract call with both `final_placement` and
`purpose_completed: true`, then the next time it is partner's turn, the right-hand opponent has passed and that contract is still
our side's last contract, the purpose axiom automatically produces Pass. It must still pass the forcing, game-forcing and reaching-game
checks; after an opponent bids on there is no automatic Pass. Only calls that explicitly declare the purpose completed get this ending;
it must not be inferred that every auction should stop merely because it reached 3NT or 5m. The system need not write a separate Pass call
after each auction of this kind.
Static private plans have their type, trump suit and call format checked when the system is loaded; an incomplete definition returns
`INVALID_PURPOSE` rather than raising a program exception at the table. If an older system does not explicitly specify the trump suit in the asking call's meaning,
its existing continuations are kept and no new private purpose is inferred.

## Conventions for strength and quality

Current strength ranges uniformly use **HCP**. Public meanings support `hcp_range`, `hcp_min` and `hcp_max`; public state effects support `min_value`/`max_value`/`value` on `opener.hcp`, `responder.hcp`, `actor.hcp`, `partner.hcp` or a seat's `.hcp`.

Ranges are collected by acting side and by the opener/responder role within a side, then intersected, with their sources retained. Private state and the other side's ranges take no part in the judgement. The axioms do not read partner's real hand as supplied by the simulator. Contradictory ranges raise an error; when an invitation answer lacks an upper or lower bound or has only an exact value, insufficient coverage is reported explicitly and no range is invented.

K–R uses the [26-step algorithm](https://rpbridge.net/8j19.htm) published by Richard Pavlicek, from the user-specified [Point Count Methods](https://rpbridge.net/ac01.htm). The basis of the calculation is saved suit by suit, computed internally to a precision of 1/20 point; the raw result is `kr_points`.

**Good/bad classification adopted by the project**: `K–R − HCP >= 0.5` is good. This dividing line is a project choice, not a definition from the source; it is configurable. Raw HCP, K–R and the difference are displayed separately.

K–R does not directly use information about partner's suit or the opponents' suit. The implementation keeps three optional contextual corrections, with default weight 0, recorded separately and never changing the pure K–R value: number of honors in partner's suit, number of honors in the opponents' suit, and side-suit shortage units when there is a definite trump fit. A second set of distribution points is not added by default.

### Zar Points (independent, conservative evaluation)

`engine/zar.py` provides an independent Zar evaluation service. The base formula is
`HCP + controls + (a+b) + (a-d)`, where `a ≥ b ≥ c ≥ d` are the four suit lengths in order
and `controls` counts A=2, K=1.

The project labels this implementation `conservative`; the fit-adjustment table is taken from
[the "Trump fit re-evaluation" section of Zar Points](https://en.wikipedia.org/wiki/Zar_Points):

- Primary trump fit: for each trump the partnership holds beyond 8, add +2 if this hand has a side-suit void,
  +1 if it has a singleton, otherwise +0.
- Secondary fit: adjusted only when both partners hold at least 3 cards in the suit;
  with 8/9/10+ combined cards, add +0/+1/+2 respectively, excluding one-sided long suits such as 1–8.

The return value keeps structured components: `hcp`, `controls`, `shape_points`,
`base_points`, `primary_fit_points`, `secondary_fit_points` and
`total_points`. The more aggressive rule in [Petkov's original description](https://www.bridgewebs.com/ocala/ZarPoints.pdf),
"+3 for every trump beyond a combined fit of 8",
and the M4 correction are deliberately not adopted, to avoid
mixing conventions with this conservative implementation. The service is not registered with BSL, Profile, the axioms, the scanner
or the call-selection flow; at present no axiom consumes its evaluation results.

## Profile configuration

```python
class Example(Profile):
    id = 'example'
    axioms = {
        # Raw HCP thresholds; not the total-strength thresholds of K–R studies.
        'game_hcp': {'N': 25, 'H': 25, 'S': 25, 'C': 28, 'D': 28},
        'quality': {
            'threshold': 0.5,
            'partner_honors': 0,
            'opponent_honors': 0,
            'fit_shortage': 0,
        },
        'four_minor_exceptions': [
            {
                'source': 'example/gadget@1:call_spec:gf_start',
                'auction': '1CP2DP4CP',
                'calls': ['4C'],
            },
        ],
    }
```

When configuration is omitted, the point/quality defaults above are used and the 4m exceptions are empty. An exception must declare its source, the current auction and the permitted calls together; source and auction may both explicitly use `*`. Only a natural 4C/4D qualifies; an artificial call must not be mistaken for a contract in which play can stop. The threshold of the agreed suit is currently used, and N is the evaluation target when no suit is agreed; this simplification can be adjusted through the system's public fit state and configuration.

Loading rejects unknown configuration, invalid weights, contradictory accept/reject tags, illegal tags, and wrong Pass definitions that can be proven statically. Policy functions have no authority to turn off the axioms.

## Return values and interface

- `/api/bid`: `status` is `selected` or `blocked`, and `axioms` is included.
- `axioms`: `obligations`, `ranges`, `evidence`, `quality`, `rejected`, `errors`, plus the current `auction` and `seat`.
- Errors contain a code, an explanation, the call and the rule source; loaded rule sources include the BSL file path.
- `/api/simulate`: `status` is `complete`, `blocked` or `limit`. `blocked` saves the failure position and the axiom report; `calls`/`records` contain only calls actually made.
- System-definition errors return HTTP 422 with structured `errors`; having no candidate at run time returns `blocked` in a normal response.
- Table keeps the replay up to the failure and shows the reason for the block, and no longer keeps retrying the same position; call tooltips show the axiom summary and K–R/HCP.

Having no compliant candidate reports `NO_COMPLIANT_CALL` and keeps the reason each candidate was excluded. New system calls are not currently created automatically. Ordinary filtering and errors from self-contradictory rules are recorded separately; if a compliant candidate exists the auction may continue, but the errors are still shown.

## Slam-purpose detection and the current generic 4NT implementation

`engine/slam_intent.py` provides information-safe slam-intent detection: it uses only the acting player's hand and partner's public lower bound
(after a 1NT opening, responder estimates 15 HCP) and does not read partner's real cards. Current thresholds:

- Notrump: a combined lower bound of ≥33, or a "good 32" (a suit of five or more cards, 9+ HCP in that suit, at least two of A/K/Q, and good K–R),
  gives small-slam intent; ≥37, or a good 36, gives grand-slam intent.
- Suit: a seven-card suit with a combined lower bound of ≥28, or a six-card suit with ≥30, gives small-slam intent; a seven-card suit with ≥33 or a six-card suit
  with ≥35, with qualifying trump quality, gives grand-slam intent. The suit grand-slam thresholds are engineering defaults awaiting confirmation from the system.

When a keycard purpose is recorded automatically, `Purpose` now saves `grand_candidate` and `combined_min`.
After 4NT asks for keycards and receives a public answer:

- Missing at least two keycards → sign off in five of the trump suit;
- Missing no keycards, trump Q confirmed and `grand_candidate` true → bid seven of the trump suit directly;
- Other cases not missing an A/Q → six of the trump suit.

**Not yet implemented**: the full policy for launching 4NT automatically, the continuation that asks for the Q, the answer table for 5NT asking for kings,
and the full simulation flow for "place the contract directly after simulation finds that the small slam qualifies / the grand slam does not". These first require deciding
the specific calls and answers for the Q ask/K ask; the implementer may not fill them in on their own authority.

## Verification and scope

Standalone axiom, K–R and engine integration tests: run in `backend`:

```text
python -m unittest tests.test_axioms tests.test_axiom_integration tests.test_hand_quality tests.test_fallback -q
```

Web regression: start the frontend, then run `node frontend/tests/axioms.browser.cjs`; it simulates blocked API results and verifies cases with/without prior calls, button disabling, safe rendering of error text, and redealing.

At the user's request, **migration of the specific example hands of the Meow 2/1 system is on hold for now**. Its old assertions are retained and may fail for lack of public ranges, invitation accept/reject tags or continuations; this is not hidden by relaxing the axiom constraints or rewriting old expectations. These differences do not mean that the standalone axiom tests fail.

The axiom layer does not read partner's real cards from deal simulation, and does not automatically rewrite hard constraints with DDS scores.
There is also a separate route-comparison experiment that can sample from public evidence and use DDS to evaluate the final contract;
its report does not yet choose calls. This version does not implement automatic candidate completion, a dedicated slam-invitation axiom,
vulnerability-dependent thresholds or complex competitive penalty choices. Handling of invitations with a range width of 0 still raises an explicit error, pending a system agreement.

## Results of this verification (2026-09-17)

- Axiom, K–R, integration and existing base-engine tests: 71 passed.
- Frontend dealing tests: 11 passed; both browser scenarios for the blocked interface passed.
- Default example hand through the actual API: `1NP4DP4HPPP` completed normally with no diagnostics.
- 14 assertions across the existing Meow 2/1 single-step and full-hand cases failed, mainly involving missing invitation-answer ranges/tags, transfers or relays without target tags, and strong-opening continuation semantics. By the user's decision they are not migrated for now, and the original assertions are retained.

## Inferring partner's strength range by simulation (an important tool for later)

When a public call does not state an exact HCP/K–R range in its public meaning (cue-bids are typical),
do not substitute a fixed rule-of-thumb value; infer its range by **simulating "what hands partner would hold to bid this way"**.

Method:

1. Constrain partner with the existing public evidence: suit lengths bid, HCP lower bound, controls shown, trumps,
   and the ranges already promised by earlier calls.
2. Sample a number of hands under the constraints, replay this auction for each hand, and keep only hands that **would make this call**.
3. By default keep **5 different partner hands**, each paired with **4 East/West layouts** (20 deals in all),
   testing several defensive layouts against the same North/South pairing to reduce card-play noise; then compute the HCP/K–R
   distribution from the retained samples and take the required percentile (for example the promised lower bound + 1.95, using the 10% percentile only when nothing is promised) as the strength
   representative for that auction.
4. The public strength of a cue-bid itself is derived from the player's previous call: a cue-bid forced by a serious 3NT keeps the previous call's
   range and carries no new information; a voluntary cue-bid raises the K–R lower bound by 2; if the original range is less than 2 points wide, instead
   bisect the original range and take the higher half (see `docs/15_daqiush_slam.md`).

"Inferring partner's range by simulation" is the core tool for later cue-bidding, slam and competitive bidding: any public call that lacks
a machine-readable range should use it first, rather than a hard-coded range. It still uses only public
evidence and sampled hypothetical hands, and does not read partner's real cards.

## Slam policy for cue-bid continuations (connected to the Stayman 4D line)

When partner cue-bids and their range is still unknown, our side can decide among three routes: if slam qualifies even when partner has no extra strength
(keycards not missing 2A/1A1Q) → 4NT; if it still does not qualify even with partner's "extra strength" → game
signoff (partner may veto it using the same simulation); otherwise continue cue-bidding. The "extra strength" threshold = the K–R lower bound promised by the cue-bid
+ 1.95 (when there is no promised lower bound, fall back to the sampled 10% percentile + 2). Whether slam
qualifies is decided first by cheap deterministic criteria, falling back to DDS only when they cannot decide. In a major, cue-bidding past 4M is allowed (the simulated
gain must be positive); in a minor, cue-bidding past 5m in search of a small slam is prohibited. On hearing a game signoff, partner simulates again; if a
qualifying slam still exists, partner vetoes the signoff (continuing with 4NT/a cue-bid), otherwise passes. For the core decision logic see
`backend/engine/cue_slam_policy.py`; the line currently connected is `1NT-2C-2H/2S-4D`,
and the other cue-bid positions still use the original authored logic.
