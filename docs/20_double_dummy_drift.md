# Double-Dummy Drift and Information Sets

**Status** — Research specification. The owner has defined the drift rates
and the information available at inference. The proposed training procedure
still needs experimental validation. Gible currently computes DDS results.
The learned calibrator and single-dummy play integration are planned.

## What a drift rate measures

Suppose South declares spades. From one information set, take 1,000 equally
weighted deals on which double-dummy play yields **exactly 10 tricks** for
South in spades. On every deal, have single-dummy players play **5♠** from
the opening lead, aiming for 11 tricks. If South makes 5♠ on 50 deals,
including any overtricks, the **+1 drift rate is 50 / 1,000 = 5%**.

Deals with a DDS result of 9 or 11 tricks are outside that denominator.
Taking 11 tricks while aiming to make 4♠ supplies no label for the 5♠ trial.
The 5% illustrates the calculation for this exact DDS group. Actual rates
must be measured. The overall chance of making 5♠ also depends on the other
DDS groups.

## Information available to the observer

Fix the **observer and decision time**. Let `I` denote what the observer can
legally know then. The information set contains the complete deals and histories
indistinguishable to that observer. Specify how the experiment weights deals
within this set. Uniform sampling subject to hard promises is one possible
baseline. Likelihoods of the observed calls may change those weights.

| Observation time | Permitted view |
| --- | --- |
| A player considering a bid | Own hand, seat, dealer, vulnerability, scoring context, calls and public disclosures so far |
| West on opening lead | West's hand, public auction and disclosures, contract, declarer, doubling and scoring context |
| After the opening lead | The relevant player's view plus exposed dummy and the cards played so far. Declarer controls dummy. |

The observer can differ from the declarer. Preserve the time of observation.
A bidder comparing candidate contracts may specify each hypothetical target
without seeing later calls, the eventual lead or the real dummy. Use a
consistent public context for each play trial or explicitly record that the
players received no auction information. Never fabricate a continuation.
Keep later observations separate from pre-lead experiments.

For a fixed observer, an identical view can hide many layouts. The model may
generalize across similar views. Report any pooling of different views as an
approximation and specify which features define the group.

## Exact DDS groups and trial labels

Fix declarer, suit or no-trump, scoring conditions, and the policies and
versions used for opening lead, declarer play and defence. Let `D` be maximum
DDS tricks on a complete deal at the start of play. For the group `D = d`,
write `A = d − 6`. Let `T(L)` count the actual tricks won by declarer's side
when playing a contract at level `L` from the outset.

For each `k` in 1, 2, 3, use the following definitions for legal target levels.

| Output | Target level L | Conditional event rate |
| --- | --- | --- |
| +k | A + k | P(T(L) ≥ 6 + L given I, D = d) |
| −k | A − (k − 1) | P(T(L) < 6 + L given I, D = d) |

For the same 1,000 deals with `d = 10`, the six experiments are as follows.

| Output | +1 | +2 | +3 | −1 | −2 | −3 |
| --- | --- | --- | --- | --- | --- | --- |
| Play target | 5♠ | 6♠ | 7♠ | 4♠ | 3♠ | 2♠ |
| Count this event | ≥11 | ≥12 | 13 | <10 | <9 | <8 |

Run each distinct legal target separately on the matched deals. These rates
need not sum to one. They cannot be differenced to obtain a distribution of
exact extra tricks. A change in target can change how both sides play.

- Skip upward levels outside 1–7. In particular, a seven-level baseline has
  no upward trial.
- For a downward target `L < 1`, play level one aiming for seven tricks and
  count down **at least** `2 − L` tricks. Thus level zero requires down two
  or worse, and level minus one requires down three or worse. Only these
  thresholds can reuse the corresponding level-one play. Apply the same rule
  if `d < 7`. See the [boundary examples](12_product_vision.md#92-define-upward-and-downward-deviations-precisely).
- Record the eligible deals, valid trials, event count, exclusions and
  uncertainty for each rate. Distinguish an empty group, an illegal target
  and a failed run from a measured zero. Report timeouts and illegal plays
  separately. With unequal sampling weights, divide weighted events by
  valid weight in the same group and report the weighting method.
- Repeated deterministic play adds no independent evidence. For stochastic
  policies, average repeats per deal before weighting deals. Preserve the
  trial seeds and report distinct deal counts.

## Proposed training experiment

### 1. Learn representations from masked observations

Use synthetic or authorized deals. Encode seats, card ownership, public call
meanings in order, and a visibility mask. Hide cards or entire hands and
predict hidden ownership, suit lengths or strength ranges. These self-supervised
targets come from the deal. Evaluate the masks actually available at inference.
Start with a simple baseline to measure whether pretraining helps.

### 2. Generate labels and train the full-information teacher

The offline controller computes DDS, selects the exact group and runs the
specified single-dummy trials. Each **player** receives only its own legal
view on each turn. Giving a player the other hands, the DDS result or the
reason for selecting the trial would invalidate the label.

The **teacher** can use the complete layout, the student's public context
and the trial target to predict the single-dummy event. Train it on the
observed binary outcomes. DDS alone supplies the group, but provides no
evidence of how often imperfect-information players make the target.
Keep role-specific policies and compute budgets fixed or identify them as
conditioning variables. A rate learned from one robot pairing applies to
that pairing until separately validated.

### 3. Distil probabilities into the partial-information student

Try a shared encoder with separate full and masked forward passes, or a
frozen earlier copy of the model as teacher. The student sees only `I` and
the declared query. Each output is indexed by a **hypothetical** DDS count
and a drift direction and distance. During training use the true `D` to
select the matching outputs for the loss. Mask unplayed and invalid labels.
At inference return the conditional rates without supplying the deal's true
DDS count. Exclude private routes, actual hidden cards and future information
from student inputs, including any cached features.

For an observed label `y` and a teacher probability `t`, one candidate target
is `(1 − λ)y + λt`, with `0 ≤ λ ≤ 1`. Stop gradients through `t` and use
binary cross-entropy on the selected student output. Tune the weight against
held-out outcomes. The same observation can produce teacher predictions of
2%, 0%, 15% and 3% on four equally likely layouts in the same DDS group.
Their mean is 5%. That conditional mean is the soft target for this view.
A student with the same view on all four deals cannot distinguish the layouts.

This is a proposed form of self-distillation with privileged training
information. Masked reconstruction is self-supervised. Learning drift from
single-dummy outcomes uses supervised labels, even when AI generates them.

### 4. Use and validate the predictions

For a single group, read its conditional rate directly. For the overall
probability of making a fixed contract `c`, obtain `q(d) = P(D = d given I)`
from legal samples and DDS, or test an auxiliary student output for it. Then
weight each group's probability of making **that same contract** by `q(d)`.
Use the complement of a failure rate only for its matching target.

For example, if 50% of the weight lies at 10 tricks, the +1 rate above
contributes 0.50 × 0.05 = 2.5 percentage points to the overall 5♠ rate.
The six outputs cover only nearby targets. Where a target lacks coverage,
report missing probability mass or run additional trials before reporting a
full estimate. Never renormalize a partial result silently.

Keep all targets, masks, repeats and equivalent variants of each deal in
one data split. Hold out entire information sets when assessing generalization
to new views. Compare raw DDS, a simple calibrated predictor, a student trained
on outcomes alone and the distilled student. Report reliability by DDS group
and target, Brier score, sample counts and uncertainty. For a fixed query and
visible view, changing the actual hidden layout must leave student predictions
unchanged. Test each new player population separately.

## Status of inputs for the experiment

The [offline kernel](21_shared_semantics.md#what-runs-today) can check
manually annotated public constraints against supplied complete deals.
Before generating training data, close the [validation gaps](08_roadmap_todo.md#current-kernel-and-outstanding-checks)
and implement observer-specific inference. Keep event origins and missing
meanings with the compiled conditions. The compiled Boolean result alone
does not encode those distinctions. An executable profile export adapter
can follow the manual path.
