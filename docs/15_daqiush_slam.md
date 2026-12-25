# Daqiush 2/1 — Slam Agreements

Recorded: 2026-10-22 (Asia/Shanghai)
Status: owner-supplied design record; not executable yet.

This extends [Daqiush 2/1](13_daqiush_2over1.md), including competitive and
preemptive contexts beyond the initial uncontested 1NT scope. All original notes
are translated below; the Chinese text is
[preserved verbatim](originals/docs/15_daqiush_slam.md). Explicit contextual exceptions must remain distinguishable;
neither conventional familiarity nor the old Meow profile supplies missing rules.

### Incomplete five-card-major follow-up

The sequence `1NT–3C–3S` does not, by itself, establish a public spade-trump
fit. In particular, the responder's possible three-card spade support is not
information that can be promoted into an automatic convention. The reviewed
`4H` idea therefore remains intentionally unimplemented: its public trigger
and subsequent continuations are not specified completely. Replay preserves an
unset trump state and selector requests at this point block instead of
inventing a keycard or control-bidding route.

Bounded exception approved 2026-10-30: the good-16–17 inquiry family defined in
[`2026-10-30-daqiush-quantitative-inquiry-routes-design.md`](superpowers/specs/2026-10-30-daqiush-quantitative-inquiry-routes-design.md)
now supplies the missing public trigger. For that family only, three-card support
uses the lowest legal other-major call (`3H–3S` or `3S–4H`) and immediately
agrees opener's shown five-card major. All other `1NT–3C–3M` hands retain the
restriction above unless separately authored.

## 1. Authoring structure

| Module | Owner-supplied behavior to represent | Important context / pending decisions |
| --- | --- | --- |
| Ordinary control bidding | Normally second-round-or-better control; skipped unbid suits deny control; voluntary cues promise two extra strength points when possible | Define the reference range and "if possible"; forced cues after an uncapped partner call promise no extras |
| Partner's long suit / shortage | Immediate cue of partner's long suit requires an honor (even Q can qualify); shortage cues wait until level five; immediate repeat after showing a singleton shows a void | Define "immediate", what Q holdings qualify, and explicit priority over ordinary skip-denial inference |
| Minor-trump cue choice | Three-way choice between a three-level cue, four-level cue, and 4m differs from a two-way choice; strong hands may start low, except unstable auctions | Requires exact candidate-set/auction definition, including the named 1NT transfer-then-3D exception |
| Critical-suit controls | Critical suit cannot ordinarily be skipped; own suit can; strong/weak roles create stated exceptions | Define role evidence, opponent suit, unique unbid suit and strength-show count |
| Compressed cue space | With two cue suits the lower cue need not show control; with one, cue shows slam interest without control promise; uncertain trumps can give multiple meanings | Preserve ambiguity instead of prematurely setting a trump or control fact |
| 5M invitations | Voluntary raise invites trump quality; voluntary unilateral 5M is a general slam invitation; an opponent suit can change it to a control request | Need criteria distinguishing raise, unilateral, forced and competitive cases |
| Forcing Pass | Can invite slam, including pass/double/pull patterns | Needs exact legal competitive contexts; does not override the existing right-hand-opponent-Pass Axiom restriction |
| Serious 3NT / 3S | Major fit plus forcing context (or an identified no-NT context) makes the bid conventional; hearts use 3S and 3NT shows S control | Define serious/inferred continuation obligations and shortage/control exceptions; retain the explicitly supplied minor-transfer exception |
| Roman keycard | Useful-void responses, Q/K handling, grand-slam invitations, direct third-round-control asks, enemy-suit stopper asks | Base four-step answer mapping, Q ask recognition, useful void eligibility and precedence remain to be confirmed |
| Interference over 4NT ask | D0P1 with the supplied P/+1 and X/+2 notation; DOPE when too high | Exact mappings and transition threshold required; do not silently substitute a textbook convention |
| Voidwood (void keycard ask) | Jump above 4S, void suit; five-step answers and specified Q/K continuations | Define applicable prefixes, useful void/safety tests, and boundary treatment at 5NT; opponents' joint strength changes meaning to invitation |
| Preempt keycard | After 2m/3m preempt, 4om asks; 0/1/1.5/2/2.5 steps; after zero next step asks Q; 4NT quantitative | Clarify half-keycard notation, exact asking applicability and continuations |
| Quantitative NT | 4NT invites 6NT nonforcing; minimum Pass, waiting/shape and ace-count replies; later 5NT signoff and six-level fit probes | Imported glyphs require confirmation; scope conflicts with previously specified special 4NT branches require explicit precedence |
| Strong action over preempt | Control-count step responses; major cue responses and natural 4oM exception | Define reference auctions, control counting and exact step maps |
| Two-suit keycard / 5NT | Supplied six-step two-suit keycard responses; multiple possible 5NT purposes | Define combined keycards/queens, triggering context and how the 5NT meanings are distinguished |
| Grand-slam invitation after asking | Skipped lower suits do not need K; higher unvisited suits remain unknown, so K permits counter-invitation only | Preserve required / not-required / unknown distinction rather than treating unknown as absence |

## 2. Confirmed follow-up answers

- Ordinary RKCB uses 1430: 5C=1/4, 5D=0/3, 5H=2 without trump Q,
  5S=2 with trump Q. The supplied void responses remain separate conditional
  alternatives whose eligibility still requires precision.
- Below the five-level trump threshold, Pass is the first ordinary response
  step (1/4); the original source specifies double as the second step. The
  normal-step interpretation is retained, with detailed remaining legal-step
  handling still to be confirmed as needed.
- If the interfering bid is at or above five of the agreed trump suit, use DOPE.
  The owner corrected the parity interpretation: O=Odd and E=Even, i.e.
  **Double=Odd, Pass=Even**. Do not use the reversed mapping suggested in an
  earlier clarification question.
- The owner requests implementing the slam framework alongside 1NT training,
  because those training auctions can reach slam. Do not defer their continuations
  merely because the first reference slice begins with 1NT.
- Slam decisions generally use sampled-deal simulation rather than a single
  point threshold. **Exception:** when considering 6NT with balanced hands and
  poor suit fit, the owner allows point counting: the partnership needs at
  least **33 combined raw HCP** to pursue 6NT. This threshold is specific to
  that balanced, poorly fitting notrump case; it is not a point ceiling for
  choosing Texas versus Jacoby or a replacement for suit-slam simulation.

### Jacoby-transfer splinter and short-suit invitations — owner update

After a Jacoby transfer to a major is accepted **without a superaccept**, a
responder who wants to explore slam may make one of the following six single
jumps in a new suit, all below 4M. The bid shows a singleton or void in that
suit (a splinter) and **immediately agrees the transferred major as trumps**:

| Ordinary transfer sequence (opponent passes omitted) | Splinter calls |
| --- | --- |
| `1NT–2D–2H` | `3S`, `4C`, `4D` (hearts agreed) |
| `1NT–2H–2S` | `4C`, `4D`, `4H` (spades agreed) |

The opener adjusts **raw HCP** for wasted values in the shown short suit,
then responds according to the adjusted strength:

| Adjusted opener strength | Response specified by owner |
| --- | --- |
| Below 15.5 | Return to 4M (including exactly 15, which the owner does not expect in current examples) |
| 15.5–16 | Make a cue bid |
| 16.5–17 | Bid 4NT to ask for keycards with the agreed major as trumps |

The owner gave the following **retained effective point values** for holdings
in the splinter suit: `A = 4`, `AQ/AQJ = 5`, `AK = 6`,
`AKQ or more = 7`, `K/KJ = 1`, `KQ or more = 1.5`, and no A/K = 0.
Adjusted strength is raw HCP less that suit's ordinary HCP, plus its retained
effective value. A 15.5–16 hand may cue past 4M when necessary. Six splinter
meanings, immediate trump agreement and the opener's adjusted responses are
now executable as a historical-auction slice. The responder's automatic choice
to enter a splinter remains disabled until the sampled-deal slam evaluator can
identify slam interest; the owner specified at least six cards in the
transferred major for that future choice. The bounded Jacoby initiation,
ordinary acceptance, confirmed superaccepts and four ordinary 1430 keycard
answers are now executable. Other cue-bid continuations remain outside this slice.

After **any** of the eight confirmed Jacoby superaccepts, all responder hands
already assigned a slam-exploration route bid `4NT` immediately to ask keycards
for the transferred major. A singleton or four-card second suit does not change
that call after superaccept. Currently the automatic selector can establish
this intent only for the approved six-card-major HCP and relative K–R quality
classes; five-card-major hands can transfer, but their later slam classification
and continuations are still unimplemented. After ordinary acceptance, the
previously recorded 4M invitation, splinter and second-suit routes retain
their distinct meanings and await the sampled-deal selector.

Trump agreement is planned as a [seventh axiom](11_axioms.md) alongside the
current six. It will distinguish unset, provisional and agreed trumps; the
meaning of a call that resolves a provisional trump is determined with the
transition order documented there. The privileges of an agreed trump are
profile-defined. Daqiush presently assigns 4NT to ask for the agreed trump's
aces/keycards and fourth-level new suits to control cues. This splinter branch
goes directly to agreed H or S; its 4NT asks keycards for that major. The
generic provisional-state transition and checks are not yet executable.

### Additional trump-agreement boundaries — owner update

Daqiush need not derive trump agreement for auctions that cannot reach a slam.
Agreement is a reference suit for later convention calls, not a commitment to
play that suit. In particular, an agreed minor may still lead to 3NT or to a
natural search for a major. An explicitly natural continuation overrides the
ordinary fourth-level-new-suit-as-control-cue interpretation and does not by
itself erase the earlier minor agreement.

Only when no authored continuation is available should a final-placement
fallback use the agreed suit as evidence and try to place the contract in one
step. The final denomination may instead be NT. Agreement must not short-circuit
a defined natural or conventional continuation. Choosing between the suit and
NT, and choosing the final level, belongs to sampled-deal simulation. Until
that evaluator is available, an uncovered Daqiush auction remains blocked.
The current engine's cheapest-legal-agreed-suit fallback is not this rule;
the Daqiush profile currently blocks uncovered auctions before it runs.

At `1NT–4C–4H` (opponents passing), responder's confirmed next choices are
**Pass** to play 4H or **4NT** to ask for heart keycards. Direct 6H was not
included in the owner's answer. The owner subsequently corrected the timing:
**do not run a new 4H-versus-6H binary decision at this point**. Texas must
have been selected earlier for a game-only route or a slam-if-keycards route;
the responder's later Pass/4NT follows that intent. Simulation for Texas versus
Jacoby belongs to the earlier responder choice and must consider intermediate
contracts and information-gathering continuations, not only the completion
rates of 4H and 6H. After an unambiguous keycard answer, the asker's saved
purpose places five or six of the agreed major and partner passes. Branches
requiring a trump-queen inquiry, a void response, or an unreachable five-level
signoff remain blocked pending specific agreements.

South African Texas immediately agrees its target major: `1NT–4C` agrees hearts
and `1NT–4D` agrees spades. The currently executable calls already write this
major to `agreed_suit` on the initial Texas call.

In minor Stayman, `1NT–2C–2D–4C` asks about minor suits; the inquiry itself does
not agree one. The owner has specified these continuations (opponent passes
omitted):

| Continuation | Public meaning | Agreement reached |
| --- | --- | --- |
| `…–4D` by opener | Four clubs | None yet |
| `…–4D–4H` by responder | Four diamonds | None yet |
| `…–4D–4S` by responder | Also four clubs | Clubs: at least eight together |
| `…–4D–4H–4S` by opener | Also four diamonds | Diamonds: at least eight together |

Once an eight-card minor fit is established in these branches, agree that minor
immediately. Other minor-Stayman continuations are not inferred from this table.

The owner also specified `1NT–2D–2H–3D–3S` as **diamonds agreed**. Responder's
subsequent `4H` is natural even though a fourth-level new suit would usually be
a cue after agreement. Diamond agreement persists; opener's later `4NT` asks
keycards for diamonds, even if the partnership was still exploring hearts.

For other short-suit invitations, the owner supplied the parallel principle:
after adjusting for wasted values in the shown short suit, a hand is weak if
its adjusted strength is at or below the applicable lower bound; otherwise it
is not weak. The lower bound belongs to the active invitation/auction context
and must be established before the rule becomes executable.

## 3. Implementation interpretation constraints

The current executable slice recognizes heart and spade Texas 4NT asks after
either +1 or +2 answer, no-shortage Stayman-fit 4NT asks, six Jacoby-splinter
4NT asks, eight Jacoby-superaccept 4NT asks, and the diamond-fit ask after a
natural 4H. For these uncontested prefixes it can
answer ordinary RKCB 1430:
5C = 1/4, 5D = 0/3, 5H = 2 without the trump queen, 5S = 2 with it. A hand
with a void does not take an ordinary answer while the special void branch is
unimplemented. An asker's private keycard purpose resolves the ordinary
answer to a five- or six-level final placement when the missing count is
unambiguous; other continuations still require explicit rules.
At `1NT–4C–4H`, a responder who chose game-only Texas follows the saved purpose
and Passes; the selector does not make a fresh binary 4H-versus-6H decision.

These are engineering constraints on recording the agreements, not extra bidding
agreements introduced by the implementer:

- Resolve the active convention and explicit exceptions before deriving public
  meaning. Do not first record a generic control promise and later leave it in
  state when a compressed-space or partner-suit exception removes that promise.
- Keep separate evidence for controls, additional strength, trump agreement,
  trump quality, keycards, queen, and requested kings. An invitation or cue may
  convey only some of these.
- Evidence is seat-owned and grounded in the public auction. "Extra two points"
  must not read partner's actual hand or silently double-count previously shown
  strength. Its baseline and consumption/reset rules require confirmation.
- Natural, splinter, control-cue, serious, keycard, quantitative, retransfer and
  grand-slam-invitation meanings are context-dependent. The same printed call
  must not acquire all of them at once merely because multiple broad modules fit.
- When more than one applicable convention still conflicts, report the ambiguity
  and obtain clarification. Simulation can compare agreed alternatives, but cannot
  define what the partners agreed a call means.
- Implement the shared slam framework alongside the 1NT slice. Supported training
  auctions must continue through the required slam branches. Competitive/preemptive
  methods can be exercised from their specified prefixes without implying that
  all preceding opening/competitive systems have been authored. Unresolved
  meanings still require clarification, not generic replacement conventions.

## 4. Clarification register

Section 2 resolves S06's base answer map and S08's DOPE threshold/parity. Their
other contextual details remain open; the original question wording is retained
below for traceability.

| ID | Missing precision / question |
| --- | --- |
| S01 | Define the additional-strength baseline, the unit of two points (HCP, K-R or other), "if possible", and how previously shown extras are consumed. Which public condition establishes an uncapped call that forces a cue? |
| S02 | Which Q holdings can immediately cue partner's long suit? Which prior shortage bid and turn count make a repeat show a void? Does the no-skip-denial exception apply only to this immediate repeat? |
| S03 | Enumerate three-choice/two-choice minor auctions and unstable exceptions; define strong/weak role thresholds, "only one chance to show strength", extreme fit, and how critical suits are identified when several candidates exist. |
| S04 | Supply precise auctions for the two-cue/one-cue rules and their forcing status. How are the stated 5M/enemy-suit/new-suit three-way meanings selected, and what distinguishes voluntary raise versus unilateral 5M? |
| S05 | Specify serious-3NT/3S applicability when NT is excluded, the return obligation, and how missing controls end exploration. Confirm how it interacts with the earlier 1NT–Stayman spade counter-invitation and minor-transfer exception. |
| S06 | What is the ordinary Roman-keycard four-step answer map? Define useful voids, conditions preventing keycard/Q misunderstanding, and the eligibility for replacing ordinary answers with 5NT/6-suit answers. |
| S07 | Resolve the apparent overlap between new-suit king-showing after a void reply and "any rebid is a grand-slam invitation" after 5NT/6X/6Y. Does a call have both attributes, or do separate contexts take priority? What does `5ª` denote? |
| S08 | Spell out interference responses: D0P1 versus the supplied `P=+1,X=+2`, DOPE answer map, and what level/remaining room switches the method. |
| S09 | For exclusion, does "above 4S" include 4NT and all later jumps, and in which agreed-trump contexts? Does exactly 5NT belong to the grand-slam-only branch? Give a concrete answer sequence including the void-suit ace counted as K. |
| S10 | Define preempt 1.5/2.5 answers and two-suit `2/5 none / low / high / have` (25无/低/高/有), including which kings/queens are counted and which suit is low/high. Confirm control-count weights and the strong-over-preempt triggering auctions. |
| S11 | Confirm imported `5§`, `5¨`, `5ª` glyphs, quantitative waiting/ace steps, and scope of "whenever a forcing raise exists, 4NT is always quantitative" relative to explicit RKCB exceptions. |
| S12 | Define the exact nonforcing-RKCB branch `1NT–2C–2X–3m–3NT–4m–4NT`: which hands may Pass and which must answer? Do not treat this as ordinary forcing keycard by default. |
| S13 | Give contexts distinguishing the three 5NT meanings (choose trumps, top honors, all first-round controls) and 1/2/3 versus 0/1/2 responses. Define counter-invitations for unknown required kings. |

## 4b. Cue public strength and continuation policy — owner update (2026-10-27)

A cue-bid publishes strength derived from the same player's previous call:

- **Forced by serious 3NT:** the range is unchanged from the previous call;
  the cue carries no new strength information.
- **Voluntary cue:** the K-R floor rises by 2 (the cue promises two more K-R
  points than the previous call). The ceiling is unchanged. If the previous
  band is narrower than those two points, the cue instead publishes the upper
  half of the original band (bisect, take the higher half).
- The partner's actual K-R range is otherwise **inferred by simulation**:
  sample hands under the public evidence, replay this process, keep only hands
  that would make the call, and read the needed percentile. See
  `docs/11_axioms.md`, "Inferring partner's strength range by simulation".

Continuation at a cue position with partner strength still unknown:

- If the slam qualifies even with no extra partner strength and the
  partnership keycards are sufficient (never missing two aces, never one ace
  plus the trump queen), ask 4NT.
- If the slam fails even with the partner's extra strength and enough
  keycards, place game. "Extra strength" means 1.95 K-R above the floor the
  cue promises; when no floor is published, the sampled 10th percentile plus
  two is used instead. That game carries signoff meaning; partner may
  override it by **re-simulating**: if a qualifying slam still exists, partner
  rejects the signoff and continues (4NT or a further cue), otherwise passes.
- Otherwise continue cue-bidding.
- Major trump: cueing above 4M is allowed only when the sampled expected score
  beats stopping in 4M/5M/6M. Minor trump: never cue above 5m to hunt a small
  slam.
- Prefer cheap deterministic tests; fall back to DDS only when nothing cheaper
  decides.

Implementation core: `backend/engine/cue_slam_policy.py`. Selector wiring and
`public_evidence` completion on the cue gadgets remain to be done.

## 5. Original owner notes — English translation

Ambiguous wording is carried over rather than resolved. The glyphs `5§`, `5¨` and
`5ª` are kept as imported because their meaning is still open (S11). The
[Chinese original](originals/docs/15_daqiush_slam.md) decides any question about the
owner's exact wording.

```text
IV. Slam bidding

Cue-bid 1: a cue-bid suit has second-round control or better (A/K/singleton/void); an unbid suit that is skipped denies control; each cue-bid promises 2 points of extra strength (if it is possible to have them). But when partner's unlimited call forces the cue-bid, that cue-bid of course guarantees no extra strength. 1. An immediate cue-bid of partner's long suit must be an honor (even Q is possible); a singleton/void waits until the five level to be cue-bid. 2. After showing a singleton, immediately cue-bidding the same suit again is a void and does not deny other controls. With a minor as trumps, in a three-way choice between a three-level cue-bid, a four-level cue-bid and 4m, the three-level cue-bid is weak (but a strong hand with control in a three-level suit also starts from the three-level suit, unless the auction is special: an unstable auction such as 1NT-2H-2S-3D); in a two-way choice, 4m is weak.  
Cue-bid 2: you may not skip control of a critical suit (the only unbid suit, or the opponents'). You may skip control of your own suit. With a clearly strong hand opposite a weak one, the strong hand may skip controls to cue-bid the suit just below the critical control; a weak hand that has only one chance to show strength may skip other suit controls to cue-bid the critical control.  
Cue-bid 3: when for some reason only two suits can be cue-bid, cue-bidding the lower does not guarantee control. When there is only one, the cue-bid simply shows slam interest (as distinct from placing game directly) [for example 1S (3D) 4D; (2S) 3H 3S] and does not promise control; if trumps are also still unclear, the cue-bid may have several meanings (perhaps wanting your own trumps, perhaps partner's). With a major as trumps, little room and a critical suit, 5M and a cue-bid past 4M respectively deny/promise control, but when the opponents have an extreme fit this changes to weak/strong (control assumed by default); when a new suit can still be cue-bid, 5M, the opponents' suit and a new suit respectively show: missing only control, missing only overall strength, missing both control and overall strength.
Example: Q: With a 19-point 6M322 where the 3 is Axx, hoping for slam opposite a hand with a singleton/void in that suit, how do you probe? A: Steer partner towards voluntarily cue-bidding that suit; whether it is a singleton/void will not be clear, and 5M may still be needed later to invite on overall strength.
A voluntary raise to 5M invites on trump quality (with two of the top three bid 6; with all of the top three there is a six-level cue-bid); a voluntary unilateral 5M is a general slam invitation; but if the opponents have bid a suit, it asks for a control in the opponents' suit (see the cue-bid section)
A forcing pass is sometimes used to invite slam, including when the next bid would be slam, or passing and then pulling partner's double yourself.
Serious 3NT: if a major fit has been found below 3NT and a game-forcing auction has been established (or an auction where 3NT cannot be played, such as after finding a 9-card fit), then 3NT (changed to 3S when H is trumps, with 3NT then showing S control) is conventional and asks partner to cue-bid; after this cue-bid, unless a control is missing, the initiator will cue-bid again to see how things stand. Correspondingly, a cue-bid when serious 3NT is available asks partner to continue cue-bidding only with extra strength. Special case: in the natural system 1NT-2S/NT-3C/D-3NT = serious; after that opener bids 4m with a minimum and cue-bids with a maximum (see the cue-bid section).
Roman keycard ask: 5NT: 0, 2 or 4 keycards with a useful void; a new suit at the six level shows 1 or 3 keycards plus a useful void (the void being lower than trumps); six of the trump suit shows 1 or 3 keycards plus a useful void (the void being higher than trumps). Showing a void requires certainty that the keycards and the trump Q will not be misunderstood, and after a void answer all of partner's new suits at the six level show a K rather than ask for one; 5ª, if not asking for the Q, transfers to 5NT — to sign off or then to show a K at the six level. After 4NT has been answered 5NT/6X/6Y, the trump Q and side-suit Ks are no longer asked for specifically, and any further bid is a grand-slam invitation (if a suit is skipped, it shows that the K of that suit is not needed). Directly after Roman keycard, a further six-level bid in a suit below trumps asks for third-round control, but if it is the opponents' suit it asks for a stopper instead.
1NT-2C-2X-3m-3NT-4m-4NT is a non-forcing Roman keycard ask.
When 4NT is interfered with, use D0P1(P=+1,X=+2) if room permits, and DOPE if too high
Exclusion keycard ask: a jump above 4S is a void keycard ask; the suit jumped in is void, and partner is asked to answer keycards in the other suits (0/3, 1/4 without Q, 1/4 with Q, 2 without Q, 2 with Q). Continuations: after a 0/3 answer, +1 asks for the Q, (below 5NT) +2 asks for Ks; after a 1/4 answer below 5NT, +1 asks for Ks (partner's A in the void suit counts as a K); after an answer above 5NT, any further bid is a grand-slam invitation (if a suit is skipped, it shows that the K of that suit is not needed). Such a jump requires confidence of slam at the corresponding level. After the opponents have jointly shown strength, it becomes a void-showing slam invitation.
Preempt keycard: after a 2/3m preempt, 4om is preempt keycard; answers: 0/1/1.5/2/2.5; after 0, the next step asks for the Q; 4NT is a natural invitation
Quantitative invitation: unlike the forcing ace ask in an auction with agreed trumps, in an auction without trumps 4NT is a quantitative invitation to 6NT and is not forcing. Partner's rebids: pass = minimum; 5§ = extra shape not yet shown, doubtful about 6NT, asks partner to answer the number of aces (14/03/2); 5¨-5ª = answers the number of aces (14/03/2). After the ace answer, partner's 5NT is a signoff and six-level suits look for a fit (how many cards exactly depends on the auction). In some auctions, a direct quantitative invitation may deny a stopper: 1C(2C)4NT; 2C2D(2S)4NT; 1C1H2D4NT. Where a forcing raise exists, 4NT is always a quantitative invitation.
Slam interest in a single suit when competing over a preempt: probe for slam in steps by control count: 1-, 2, 3, 4+. For a competitive cue-bid over a major, probe for slam in steps by control count: 4D, 4M, 4NT: 3-4, 5+ with control, 5+ without control [4oM is still natural]
Changes to slam bidding after the opponents show strength: over partner's preemptive 2M overcall, 4m is still a fit-showing bid but no longer invites slam; when the opponents show strength, void keycard becomes a void-showing slam invitation
Two-suit keycard: 14/03/25 none/25 low/25 high/25 have
Possible meanings of 5NT: choose trumps, or ask for top honors (1/2/3 or 0/1/2), or (after partner cue-bids a control or bids 5M) all first-round controls held
When inviting a grand slam after asking for aces: the K of a skipped (lower) suit is not needed; for a (higher) suit not yet reached it is unknown whether the K is needed, so holding that K you can only counter-invite.
```

## Implementation notes — Voidwood and grand-slam acceptance

Voidwood (void keycard ask) replaces the old prefix-specific exclusion gadget. The
profile registers `voidwood`; new meanings and state use `voidwood_ask`,
`voidwood_answer`, and method `voidwood`.

- Eligible only with a confirmed trump, no pending keycard inquiry, a void in
  the bid suit, a bid suit different from trumps, the one-level jump in that
  suit at 4S or higher, five remaining answer steps, and a passing safety
  check.
- The bid suit's ace is not a keycard. Four effective keycards remain: the
  three non-void aces and the trump king.
- Five answers: 0/3; 1/4 without trump Q; 1/4 with trump Q; 2 without Q;
  2 with Q.
- Safety: every answer category compatible with the asker's own count is
  checked. The ask is rejected when a nonzero answer forces six of the trump
  while the partnership may still be missing two of the four keycards. A zero
  answer that can stop at five of trumps does not make the ask unsafe.
- `1NT-2H-2S`: 5C / 5D / 5H show a void in C / D / H, spades trump.
- `1NT-2D-2H`: 4S / 5C / 5D show a void in S / C / D, hearts trump.
- Confirmed-trump example: `1NT-2H-2S-3D-3H` agrees diamonds, so `5C` is a
  club-void Voidwood. The same diamond state is reached by
  `1NT-2D-2H-3D-3S`.
- After 0/3, +1 asks the trump Q and +2 (while below 5NT) asks kings; after a
  1/4 answer below 5NT, +1 asks kings. The void ace counts as that suit's
  king; a king answer may not pass six of the trump. An answer of 5NT or
  higher leaves every continuation by the asker as a grand-slam invitation.

Grand-slam acceptance (`engine/grand_slam_policy.py`) is unchanged from the
previous slice:

- A non-quantitative grand invitation (king ask, control invite) assumes the
  acceptor's hand is in the best 15% of its promised range. Accept seven only
  inside that quantile.
- Quantitative 5NT invites the top 50% of the range (analogous to
  quantitative 4NT for a small slam): `1NT-5NT`, `1NT-2C-2D-5NT`,
  `1NT-3C-3D-5NT`, and `1NT-2H-2S-5NT`.
- With sampled deals and a double-dummy solver, the seven-level completion
  rate must also reach 50%; without a solver the deterministic quantile
  decides.
- The six-of-trump grand invite accepts with a top-15% 1NT hand (17 HCP or
  K-R 18) holding the trump queen.


## Implementation notes — ordinary RKCB continuations

The ordinary (`method='rkcb_1430'`) engine reads the latest public
`keycard_context` record and never reuses Voidwood or NFRKCB state.

- Answers remain 5C=1/4, 5D=0/3, 5H=2 without trump Q, 5S=2 with trump Q.
- A void is useful when it is not trumps and not a suit partner naturally
  showed at four or more cards. With a useful void, 5NT shows 0/2/4 and an
  unspecified void; six of a lower void shows 1/3 and that exact void; six of
  trumps shows 1/3 and a higher void. Only the exact-void answer publishes its
  suit.
- When the answer category leaves more than one keycard count possible, the
  engine prunes mathematically impossible counts. If one count remains it
  decides deterministically; otherwise it samples category-consistent partner
  hands and compares the exposed continuations. Without sampling or DDS it
  returns a structured TD instead of guessing.
- The lowest legal step above a 5C/5D answer, excluding five of trumps, is the
  queen ask. It takes precedence over any 5S relay. The queen-ask answer table
  is not authored yet, so the asker's next turn reports
  `QUEEN_ASK_CONTINUATION_UNAUTHORED`.
- 5S is a relay only when it is legal and is not the queen ask. A responder
  forced to 5NT uses the only authored completion; the asker then Passes a
  rescue relay or shows its lowest legal side king. With no showable king it
  returns to six of trumps, otherwise TD.
- After a direct high answer (5NT or a six-level void/trump answer), Pass
  places the current contract. A legal lower six-level side-suit bid is a grand
  invitation, never a specific king ask. Seven of trumps is final. Skipped
  six-level side suits between the answer and invitation enter
  `not_required_kings`; higher suits stay unknown.
- The responder accepts with seven of trumps when the grand policy qualifies,
  counter-invites once with the lowest still-unknown higher king, or rejects
  with six of trumps. The original asker then chooses six or seven from
  sampled evidence. No second counter-invitation is allowed.
- Voidwood, quantitative 4NT, and NFRKCB are separate methods. Completed or
  disrupted frames expose no generic ordinary continuation.

## Derived semantics boundary

`docs/19_derived_semantics.md` documents the separate derivation layer, which
is enabled per profile with `derived_semantics=True`. It fills otherwise undefined 4NT, NFRKCB, three-level fit, 6NT, and Pass meanings
after explicit profile calls and committed purposes. Derived 4NT keycard uses
`method='rkcb_1430'` and then follows the ordinary-RKCB continuations above.
NFRKCB uses `nfrkcb_offer`/`nfrkcb_answered`, and Voidwood keeps `voidwood`;
these methods are never aliases.
