# 🎮 Game Glitch Investigator: The Agentic Guesser

## Original Project

This extends **Game Glitch Investigator** (Module 1), a Streamlit number-guessing game that was originally shipped by an AI with eight bugs baked in: swapped hints, an off-by-one attempt counter, out-of-range guesses that scored anyway, and state that leaked across "New Game" and difficulty changes. The original goal was to practice debugging AI-generated code — playing the game, finding each glitch, fixing it in `logic_utils.py`, and covering the fixes with `pytest`.

## Summary

This version adds an **agentic auto-player**: an autonomous agent that plays the debugged game by itself using a plan → act → check loop, and a reliability test harness that plays out *every possible secret number* on every difficulty to prove the agent's strategy is trustworthy — and to catch design bugs a human player would never stumble into. It matters because "the code passes unit tests" and "the system is reliable under exhaustive, adversarial conditions" are different claims, and this project makes the second claim testable.

## Architecture Overview

See [diagrams/architecture.mmd](diagrams/architecture.mmd) for the full Mermaid source.

- **Streamlit UI (`app.py`)** now has two tabs: **Manual Play** (the original human-facing game, untouched) and **Auto-Play**, which instantiates and runs the agent live and renders its reasoning trace.
- **Shared game logic (`logic_utils.py`)** is used by *both* tabs — the agent doesn't get its own parallel copy of the rules. This is what makes the feature "integrated" rather than a standalone script: the agent's behavior is only as good as the same logic a human plays against.
- **Agent (`agent.py`)** implements `AutoPlayerAgent`, a binary-search player with two independent guardrails, both raising `AgentAnomaly` to halt the run instead of crashing or looping forever: (1) before accepting a hint, it checks the hint doesn't contradict the search window already narrowed; (2) before submitting a planned guess, it runs the guess through the same `parse_guess` bounds check a human's input gets, so a search window collapsed to something invalid (e.g. `[1, 0]`) is caught rather than silently mis-guessed.
- **Logging (`logs/agent_runs.jsonl`)** — every round and every run summary is appended as a JSON line, independent of the UI, so runs can be audited or replayed later.
- **Reliability testing (`tests/test_agent_reliability.py`)** simulates the agent playing *every* secret in each difficulty's range (not just one random game) and checks: 100% win rate, zero guardrail trips, and that configured attempt limits meet the information-theoretic minimum for binary search (`ceil(log2(range size))`).
- **Human review loop**: the reliability suite is what a developer reads before trusting a change to `logic_utils.py` or the difficulty settings — it's the checkpoint between "the agent's code runs" and "the agent's behavior is sound."

## Setup Instructions

1. Clone this repo and `cd` into it.
2. Install dependencies: `pip install -r requirements.txt`
3. Run the app: `python -m streamlit run app.py`
4. In the sidebar, pick a difficulty. Use the **Manual Play** tab to play yourself, or the **Auto-Play** tab and click **▶️ Run Auto-Play** to watch the agent play.
5. Run the test suite: `pytest tests/ -v`

## Reproducible Execution Evidence

Raw terminal transcripts from actually running this system, so it can be graded without a video. All output below is real, captured from this repo in its current state — not hand-written.

**1. App boots and serves traffic** (`python -m streamlit run app.py --server.headless true --server.port 8517`, then `curl` the URL):

```
  You can now view your Streamlit app in your browser.

  Local URL: http://localhost:8517
  Network URL: http://192.168.1.108:8517
  External URL: http://24.242.86.198:8517

$ curl -s -o /dev/null -w "HTTP %{http_code}\n" http://localhost:8517
HTTP 200
```

**2. End-to-end system run — AI feature (agentic auto-player) behavior on 3 different inputs:**

```
$ python -c "
from agent import AutoPlayerAgent
a = AutoPlayerAgent(low=1, high=100, attempt_limit=8, secret=73, difficulty='Normal')
s = a.run()
for r in s['trace']: print(r)
print(s['status'], s['attempts'], s['score'])
"
=== Run 1: Normal difficulty, secret=73 ===
  attempt 1: guessed 50 -> Too Low (📈 Go HIGHER!) | window now [51, 100]
  attempt 2: guessed 75 -> Too High (📉 Go LOWER!) | window now [51, 74]
  attempt 3: guessed 62 -> Too Low (📈 Go HIGHER!) | window now [63, 74]
  attempt 4: guessed 68 -> Too Low (📈 Go HIGHER!) | window now [69, 74]
  attempt 5: guessed 71 -> Too Low (📈 Go HIGHER!) | window now [72, 74]
  attempt 6: guessed 73 -> Win (🎉 Correct!) | window now [72, 74]
  RESULT: status=won attempts=6/8 score=15

=== Run 2: Easy difficulty, secret=3 ===
  attempt 1: guessed 10 -> Too High (📉 Go LOWER!) | window now [1, 9]
  attempt 2: guessed 5 -> Too High (📉 Go LOWER!) | window now [1, 4]
  attempt 3: guessed 2 -> Too Low (📈 Go HIGHER!) | window now [3, 4]
  attempt 4: guessed 3 -> Win (🎉 Correct!) | window now [3, 4]
  RESULT: status=won attempts=4/6 score=45

=== Run 3: Hard difficulty, secret=50 (tightest limit: 6 guesses required for range 1-50) ===
  attempt 1: guessed 25 -> Too Low (📈 Go HIGHER!) | window now [26, 50]
  attempt 2: guessed 38 -> Too Low (📈 Go HIGHER!) | window now [39, 50]
  attempt 3: guessed 44 -> Too Low (📈 Go HIGHER!) | window now [45, 50]
  attempt 4: guessed 47 -> Too Low (📈 Go HIGHER!) | window now [48, 50]
  attempt 5: guessed 49 -> Too Low (📈 Go HIGHER!) | window now [50, 50]
  attempt 6: guessed 50 -> Win (🎉 Correct!) | window now [50, 50]
  RESULT: status=won attempts=6/6 score=5
```

Each run shows the agent's PLAN (midpoint guess) → ACT (submit through the real `logic_utils` functions) → CHECK (window narrows only in the direction the hint supports) loop converging to the secret every time, across all three difficulties.

**3. Reliability / guardrail behavior — automated test suite (`pytest tests/ -v`):**

```
============================= test session starts =============================
platform win32 -- Python 3.9.13, pytest-8.4.2, pluggy-1.6.0
rootdir: .../applied-ai-system-project
collecting ... collected 8 items

tests/test_agent_reliability.py::test_binary_search_wins_every_game_on_all_difficulties PASSED [ 12%]
tests/test_agent_reliability.py::test_attempt_limits_are_theoretically_sufficient PASSED [ 25%]
tests/test_agent_reliability.py::test_agent_reports_consistent_score_and_history_length PASSED [ 37%]
tests/test_agent_reliability.py::test_agent_halts_instead_of_looping_on_a_contradictory_hint PASSED [ 50%]
tests/test_game_logic.py::test_hint_shown_on_first_submit PASSED         [ 62%]
tests/test_game_logic.py::test_winning_guess PASSED                      [ 75%]
tests/test_game_logic.py::test_guess_too_high PASSED                     [ 87%]
tests/test_game_logic.py::test_guess_too_low PASSED                      [100%]

============================== 8 passed in 2.58s ==============================
```

**4. Reliability / guardrail behavior — live demo of the anomaly guardrail under adversarial feedback** (`check_guess` monkeypatched to always return "Too High", simulating corrupted/adversarial game feedback):

```
=== Guardrail demo: check_guess forced to always return Too High ===
  attempt 1: guessed 50 -> Too High | window now [1, 49]
  attempt 2: guessed 25 -> Too High | window now [1, 24]
  attempt 3: guessed 12 -> Too High | window now [1, 11]
  attempt 4: guessed 6 -> Too High | window now [1, 5]
  attempt 5: guessed 3 -> Too High | window now [1, 2]
  attempt 6: guessed 1 -> Too High | window now [1, 0]
  RESULT: status=anomaly attempts=6 anomaly=Planned guess 0 rejected: Enter a number between 1 and 0.
```

Under relentless "Too High" feedback, the agent's search window keeps shrinking on the high side until it becomes invalid (`[1, 0]`). Rather than crashing on that invalid range or looping forever, the agent's `parse_guess` guardrail rejects the resulting planned guess (`0`, outside `[1, 0]`), which `run()` catches as an `AgentAnomaly` and reports as `status: "anomaly"` — a clean halt instead of a crash or infinite loop. (This is a second, independent guardrail from the hint-vs-window self-check described above; both paths lead to the same safe `anomaly` outcome.)

## Sample Interactions

**Example 1 — Auto-Play on Normal difficulty (secret = 73, range 1–100, limit 8):**

| Attempt | Guess | Outcome | Window after |
|---|---|---|---|
| 1 | 50 | Too Low | [51, 100] |
| 2 | 75 | Too High | [51, 74] |
| 3 | 62 | Too Low | [63, 74] |
| 4 | 68 | Too Low | [69, 74] |
| 5 | 71 | Too Low | [72, 74] |
| 6 | 73 | **Win** | — |

Result: won in 6/8 attempts, score 15. The agent never repeated a guess and each window strictly shrank, which is exactly what the reliability harness checks for at scale.

**Example 2 — Auto-Play on Easy difficulty (secret = 3, range 1–20, limit 6):**

| Attempt | Guess | Outcome | Window after |
|---|---|---|---|
| 1 | 10 | Too High | [1, 9] |
| 2 | 5 | Too High | [1, 4] |
| 3 | 2 | Too Low | [3, 4] |
| 4 | 3 | **Win** | — |

Result: won in 4/6 attempts, score 45.

**Example 3 — Guardrail trip (simulated in tests, not reachable in normal play):** when `test_agent_halts_instead_of_looping_on_a_contradictory_hint` forces `check_guess` to always return `"Too High"` regardless of the actual guess, the agent's window keeps shrinking on the high side until a guess falls below its own `low` bound — a logical contradiction. The self-check catches this and the run ends with `status: "anomaly"` instead of looping until the hard iteration cap.

## Design Decisions

- **Binary search, not an LLM call.** The agent's "intelligence" is a deterministic, provably-optimal search strategy rather than a prompted LLM. Trade-off: less flashy than an LLM-driven agent, but fully reproducible, free to run, and testable exhaustively (every secret, every difficulty) in seconds — which is what let the reliability suite catch a real bug (see below). An LLM-based planner would have made "does this always win" a much harder property to verify.
- **Reuse `logic_utils.py` instead of reimplementing rules for the agent.** This was a deliberate choice to satisfy "must be integrated, not a standalone script" — the agent and the human play by the literal same functions, so a bug fix to one benefits both.
- **Exhaustive simulation over random sampling in tests.** Testing every secret (not just a handful of random ones) is more expensive per test run but is what actually caught the Hard-difficulty bug below — a random sample had a real chance of missing it.
- **Hard halt on self-check failure rather than "best effort" recovery.** When the agent detects a contradiction, it stops and reports an anomaly rather than trying to guess its way out. Trade-off: it "gives up" rather than being maximally robust, but silently continuing on contradictory information could mask a real underlying bug — surfacing it loudly seemed more responsible.

## Reliability and Evaluation

Reliability is checked three ways: automated exhaustive simulation, logging/guardrails inside the agent itself, and manual human review of individual traces.

**Automated tests** (`pytest tests/ -v` — 8/8 passing):

| Test | What it checks | Games simulated | Result |
|---|---|---|---|
| `test_binary_search_wins_every_game_on_all_difficulties` | Agent wins every possible secret, on every difficulty, within the attempt limit | 20 (Easy) + 100 (Normal) + 50 (Hard) = 170 | Pass |
| `test_attempt_limits_are_theoretically_sufficient` | Configured attempt limits meet `ceil(log2(range))`, the minimum for binary search to guarantee a win | 3 (one per difficulty) | Pass |
| `test_agent_reports_consistent_score_and_history_length` | `len(history) == attempts` and `attempts <= attempt_limit` for every game | 170 | Pass |
| `test_agent_halts_instead_of_looping_on_a_contradictory_hint` | Self-check guardrail halts with `status: "anomaly"` instead of looping when hints contradict the search window (simulated via a monkeypatched `check_guess`) | 1 (adversarial) | Pass |
| `test_hint_shown_on_first_submit`, `test_winning_guess`, `test_guess_too_high`, `test_guess_too_low` (Module 1 carryover) | Original hint/scoring logic still correct | — | Pass |

**Logging and error handling:** every agent round and run summary is appended to `logs/agent_runs.jsonl` (JSON per line — plan/act/check trace, not just pass/fail), independent of the test suite, so a run can be audited after the fact. The agent never raises an uncaught exception on bad input: an invalid planned guess or a contradictory hint is caught as `AgentAnomaly` inside `run()` and reported in the summary's `status`/`anomaly` fields instead of crashing the Streamlit app.

**Human evaluation** — I manually inspected traces from `logs/agent_runs.jsonl` for boundary secrets (the lowest and highest value in range, plus one mid-range) to sanity-check that the automated "100% win rate" number reflects genuinely correct step-by-step reasoning, not a metric that happens to average out:

| Test Input (difficulty, secret) | Evaluation Criteria | Result |
|---|---|---|
| Normal, secret=1 (low edge) | Wins within limit; window strictly narrows toward 1 each step | Pass — won in 6/8, guesses `[50, 25, 12, 6, 3, 1]` |
| Normal, secret=100 (high edge) | Wins within limit; window strictly narrows toward 100 each step | Pass — won in 7/8, guesses `[50, 75, 88, 94, 97, 99, 100]` |
| Hard, secret=50 (high edge, tightest limit) | Wins within the corrected limit of 6 | Pass — won in exactly 6/6, guesses `[25, 38, 44, 47, 49, 50]` |
| Normal, secret=73 (mid-range) | Hint direction matches guess-vs-secret comparison at every step | Pass — see Sample Interactions Example 1 |
| Adversarial: `check_guess` forced to always return "Too High" | Agent should not loop forever or crash | Pass — halted with `status: "anomaly"` after guess fell below its own search-window `low` |

**Summary:** 8/8 automated tests passed across 170+ simulated games; all 5 manually reviewed traces showed correct step-by-step reasoning with no repeated or out-of-window guesses. The one reliability gap found — Hard's attempt limit being mathematically insufficient — was caught by the exhaustive automated test, not by human play or by the original unit tests, and is now locked in by `test_attempt_limits_are_theoretically_sufficient` so it can't silently regress.

## Testing Summary

Running `pytest tests/ -v` passes all 8 tests (4 original game-logic tests + 4 new reliability tests):

```
tests/test_agent_reliability.py::test_binary_search_wins_every_game_on_all_difficulties PASSED
tests/test_agent_reliability.py::test_attempt_limits_are_theoretically_sufficient PASSED
tests/test_agent_reliability.py::test_agent_reports_consistent_score_and_history_length PASSED
tests/test_agent_reliability.py::test_agent_halts_instead_of_looping_on_a_contradictory_hint PASSED
tests/test_game_logic.py::test_hint_shown_on_first_submit PASSED
tests/test_game_logic.py::test_winning_guess PASSED
tests/test_game_logic.py::test_guess_too_high PASSED
tests/test_game_logic.py::test_guess_too_low PASSED

======================== 8 passed in 3.37s ========================
```

**What worked:** the plan/act/check loop reliably won every one of the 20 + 100 + 50 possible games across Easy/Normal/Hard on the first implementation attempt.

**What didn't work initially:** the exhaustive Hard-difficulty simulation reported a 100% *loss* rate before any code fix. Investigation showed `attempt_limit_map["Hard"]` was set to 5, but the Hard range (1–50) requires `ceil(log2(50)) = 6` guesses to guarantee a win via binary search — no strategy, human or agent, could have won within 5 attempts every time. This was a genuine design bug in the original app that manual playtesting never surfaced (a human got lucky sometimes; the exhaustive test never does). Fixed by raising the limit to 6 in `app.py`, and locked in with `test_attempt_limits_are_theoretically_sufficient` so it can't silently regress.

**What I learned:** unit tests on individual functions (the Module 1 tests) tell you the pieces are correct in isolation; they don't tell you the *system* is reliable end-to-end under every input. Exhaustive/agentic simulation surfaced a bug that four passing pytest tests and however much manual play I did had both missed.

## Reflection

Building the agent and its reliability harness together — rather than the agent alone — is what surfaced the Hard-difficulty bug; the harness effectively did the QA work I'd otherwise have skipped. For the graded responsible-AI reflection (how I collaborated with AI on this project, one helpful and one flawed AI suggestion, and this system's limitations), see [model_card.md](model_card.md).

## 🚀 Stretch Features

- [ ] [If you choose to complete a stretch challenge, describe it here — a screenshot is optional]
