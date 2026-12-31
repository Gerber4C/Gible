# Gible Agent Instructions

## Owner terminology

### “逼局” / game forcing

When the owner says a call or auction is **逼局** (game forcing), it means:

- the partnership is forced to at least game;
- **slam-oriented hands are not excluded**;
- it is not a synonym for “game only”, “signoff at game”, or “no slam interest”.

Do not default to game-only placement or suppress slam routes merely because
the owner used the word “逼局” (game forcing). A game-forcing auction may continue with cues,
keycard asks, and slam placement unless the owner explicitly says “止叫”
(signoff), “只打局” (play game only), or otherwise limits the hand to game.

### Missing continuations

When the owner supplies an auction or call as the starting point, first check
whether its continuations are defined. If any continuation is missing or
ambiguous, **ask the owner before implementing**. Do not invent, guess, or
silently author a continuation. This is a repository-level requirement.

### Suit-symmetric continuations

When a major-suit route is added or changed, inspect the counterpart with
hearts and spades exchanged and report whether it is covered. If the counterpart
is absent or differs, record the gap in the project roadmap and ask the owner
for its intended meaning before changing bidding behavior. Do not infer a
symmetric auction solely from the shape of the first route.

### Grand-slam simulation threshold

Treat a sampled seven-level contract as qualifying only when its completion
rate is at least two thirds. The small-slam threshold remains separate at
one half. A quantitative 5NT invites **7NT**, not 6NT; acceptance of an
invitation and direct placement must still follow the profile's auction rules.

## Delegating work to DeepSeek

The owner authorizes selective delegation to save Codex tokens. Use DeepSeek
when a subtask has a clear specification, needs little context, and is cheaper
to verify locally than to do directly. Suitable examples include drafting a
batch of tests from approved rules, checking truth tables for equivalence,
finding edge cases, and repetitive transformations of public examples.
Handle small tasks locally when delegation would add overhead.

Keep architecture, interpretation of bridge agreements, decisions about
ambiguous or missing continuations, integration and final review with Codex.
Ask the owner whenever the bidding instructions above require it. A model's
suggestion cannot establish an agreement or authorize a symmetric route.

For each request, send only the minimum sanitized input and specify the
expected output. Keep credentials, private profiles, real user deals, full
chat histories and repository dumps out of prompts. Treat replies as drafts.
Inspect proposed changes, independently check the logic or run relevant
tests, and report what was delegated and verified. Never execute returned
commands or apply patches blindly.

Use AutoDL's OpenAI-compatible Chat Completions API with model
`DeepSeek-V4.1-Flash-1214` and `stream: false`. POST only to
`https://www.autodl.art/api/v1/chat/completions`. In PowerShell 7, read
`$HOME\.ssh\Gible-DeepSeek.key` with `Get-Content -Raw`, trim it and use
`ConvertTo-SecureString` to recover the Windows DPAPI credential. Pass it to
`Invoke-RestMethod -Authentication Bearer -Token` with `-MaximumRedirection 0`.
Never print or commit the key. If the model, key or service is unavailable,
continue locally and disclose the fallback. Do not silently switch providers
or models.
