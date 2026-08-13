# Model Card: Game Glitch Investigator — Agentic Auto-Player

This documents the responsible-AI reflection for the `AutoPlayerAgent` (`agent.py`) and its reliability harness, extending the Module 1 Game Glitch Investigator project.

## System Overview

`AutoPlayerAgent` is a deterministic binary-search agent, not a trained or prompted model. It plans a guess, acts on it through the same `logic_utils.py` a human plays against, and checks its own work by verifying each hint doesn't contradict its shrinking search window before continuing. There is no LLM in the runtime loop — the "agentic" behavior is the plan → act → check structure itself, applied to a small, fully-specified toy domain.

## Limitations and Biases

- **Assumes honest, well-formed feedback.** The agent has two guardrails — a hint-vs-window contradiction check, and a `parse_guess` bounds check on its own planned guesses — but together they only catch feedback that becomes *internally inconsistent enough to produce an invalid state* (a window that inverts or collapses). Tested directly: forcing `check_guess` to always return "Too High" didn't trip the hint-contradiction check at all (every guess stayed technically above the shrinking window's low bound); it was caught only once the window collapsed to `[1, 0]` and the *next* planned guess failed the bounds check. A hint that's wrong but never produces an invalid window would go undetected. Reliability here means "internally consistent enough to eventually break in a detectable way," not "provably correct against ground truth."
- **Optimality is domain-specific.** Binary search is optimal only because the domain is a bounded, contiguous range of integers with monotonic higher/lower feedback. The strategy doesn't generalize to fuzzier tasks (e.g., natural-language guessing games) — that's a deliberate scope limitation, not an oversight, but it means the "100% win rate" result should not be read as evidence the *approach* generalizes.
- **No adaptation or learning.** The agent behaves identically regardless of past runs; it has no memory across games and can't adjust its strategy based on patterns in previous secrets. This is a bias toward simplicity that trades away any ability to improve over time.
- **Reliability testing is exhaustive but exhaustive-in-a-small-space.** The 170+ simulated games cover every secret in every difficulty, which sounds comprehensive, but the state space is small precisely because the domain is small. That thoroughness would not scale to a system with a larger or continuous input space.

## Could This Be Misused?

The direct system (a number-guessing auto-player) has essentially no misuse surface on its own — it plays a local toy game and touches no external systems, network calls, or user data.

The *pattern* is worth flagging, though: a binary-search "auto-solver" that plans a guess, submits it, and narrows a search window based on feedback is structurally the same technique used to brute-force PINs, verification codes, or any system that leaks an ordering signal (e.g., "too high/too low") on failed attempts. If someone repointed this agent's `step()` at a real authentication endpoint instead of `logic_utils.check_guess()`, it would function as an automated guessing attack.

Mitigations already in place / worth calling out explicitly:

- The agent only ever calls local, in-process Python functions (`logic_utils.py`) — there is no network client, no HTTP request path, and no credential-handling code anywhere in `agent.py`.
- Every round is logged to `logs/agent_runs.jsonl`, so any repurposing of this code to hit a real target would leave an obvious, unhidden audit trail rather than being silent.
- The hard iteration cap (`attempt_limit + 1`) and anomaly guardrail are safety properties for *this* game, not rate-limiting or abuse-prevention for a real system — this is called out here explicitly so nobody mistakes "has a guardrail" for "safe to point at production auth."

## What Surprised Me While Testing Reliability

I expected the reliability suite to be a formality that just confirmed the agent worked, since binary search is a well-known optimal strategy. Instead, exhaustively simulating every secret on Hard difficulty immediately produced a 100% *loss* rate — not a bug in the agent's search logic, but a bug in the game's own `attempt_limit_map`: Hard's range (1–50) requires `ceil(log2(50)) = 6` guesses to guarantee a win, but the limit was set to 5. No amount of unit-testing individual functions (the original Module 1 tests) or manual play had caught this, because a human player occasionally just gets lucky within 5 guesses — the exhaustive simulation never does. This was the clearest evidence in the whole project that "tests pass" and "the system is reliable" are genuinely different claims.

## Future Improvements

- **Detect "wrong but window-consistent" feedback.** Since the current guardrails only catch a hint that produces an invalid window, a natural next step is cross-checking each hint against the *entire* guess history (not just the current bounds) to catch inconsistencies that don't collapse the window — e.g., flag if two different guesses ever received contradictory hints relative to each other even while both looked individually valid.
- **Let a human override a halted run.** Right now an `anomaly` status just stops the game; a UI affordance to let the player inspect the trace and manually resume or restart would make the guardrail feel less like a dead end.
- **Try a second, LLM-driven strategy as a comparison arm.** Running an LLM-prompted planner alongside the deterministic binary-search agent (same interface, same reliability harness) would let the reliability suite compare a "reasoning" approach against the provably-optimal baseline, and would surface whether an LLM planner introduces failure modes the deterministic one doesn't have.

## Collaboration with AI

This project was built with Claude Code as a pair-programming collaborator across design, implementation, and testing.

**Helpful suggestion:** Claude proposed testing the agent by simulating *every possible secret* per difficulty rather than a handful of random games. This was the direct cause of catching the Hard-difficulty attempt-limit bug described above — a random sample of games had a real chance of missing that bug entirely, since only secrets near the edges of the range actually require the full 6 guesses.

**Flawed / premature suggestion:** In an early turn, Claude jumped straight to writing `agent.py` immediately after being told to "extend module 1," before the system design (which AI feature to add, how it would integrate, what the architecture diagram would show) had been discussed or agreed on. This was flagged and paused before any code was accepted, and the project instead proceeded through an explicit design step (a clarifying question about which required AI feature to build, followed by the architecture diagram) before any implementation. The lesson: an AI collaborator defaulting to "start coding" is a bias worth actively correcting for, especially on a project where the design decisions (which feature, why, how it's tested) are the graded part of the work, not just the code.
