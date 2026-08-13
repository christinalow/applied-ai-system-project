"""Agentic auto-player for Game Glitch Investigator.

Implements a plan -> act -> check loop that autonomously plays the guessing
game using the same logic_utils functions the human-facing app uses. Every
round is logged as structured JSON so a run can be replayed or aggregated by
the reliability test suite in tests/test_agent_reliability.py.
"""
import json
import logging
import os

from logic_utils import check_guess, parse_guess, update_score

LOG_DIR = os.path.join(os.path.dirname(__file__), "logs")
LOG_PATH = os.path.join(LOG_DIR, "agent_runs.jsonl")

logger = logging.getLogger("auto_player")
if not logger.handlers:
    os.makedirs(LOG_DIR, exist_ok=True)
    handler = logging.FileHandler(LOG_PATH, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


class AgentAnomaly(Exception):
    """Raised when the agent's self-check catches inconsistent game feedback."""


class AutoPlayerAgent:
    """Plays one round of the guessing game via binary search.

    PLAN: pick the midpoint of the current [low, high] search window.
    ACT: submit that guess through the real parse_guess/check_guess logic.
    CHECK: verify the hint is consistent with the guess history so far, then
    shrink the search window accordingly. If the game ever returns a hint
    that contradicts previously narrowed bounds, that's a guardrail trip
    (a real bug, or the secret changed under the agent) and the run halts
    instead of guessing forever.
    """

    def __init__(self, low, high, attempt_limit, secret, difficulty="Normal"):
        self.low = low
        self.high = high
        self.attempt_limit = attempt_limit
        self.secret = secret
        self.difficulty = difficulty
        self.score = 0
        self.attempts = 0
        self.history = []
        self.trace = []
        self.status = "playing"

    def plan(self):
        return (self.low + self.high) // 2

    def _self_check(self, guess, outcome):
        # Guardrail: a "Too High" outcome must never be below the window's
        # current low bound (and vice versa) - that would mean the window
        # was narrowed incorrectly on a prior turn.
        if outcome == "Too High" and guess < self.low:
            raise AgentAnomaly(
                f"Hint 'Too High' for guess {guess} contradicts search low={self.low}"
            )
        if outcome == "Too Low" and guess > self.high:
            raise AgentAnomaly(
                f"Hint 'Too Low' for guess {guess} contradicts search high={self.high}"
            )

    def step(self):
        guess = self.plan()

        ok, guess_int, err = parse_guess(str(guess), self.low, self.high)
        if not ok:
            # Guardrail: if the agent's own plan produces an invalid guess,
            # don't burn an attempt on it - record and halt instead of
            # looping.
            raise AgentAnomaly(f"Planned guess {guess} rejected: {err}")

        outcome, message = check_guess(guess_int, self.secret)
        self._self_check(guess_int, outcome)

        self.attempts += 1
        self.history.append(guess_int)
        self.score = update_score(self.score, outcome, self.attempts)

        if outcome == "Too High":
            self.high = guess_int - 1
        elif outcome == "Too Low":
            self.low = guess_int + 1
        elif outcome == "Win":
            self.status = "won"

        record = {
            "difficulty": self.difficulty,
            "attempt": self.attempts,
            "guess": guess_int,
            "outcome": outcome,
            "message": message,
            "score": self.score,
            "window": [self.low, self.high],
        }
        self.trace.append(record)
        logger.info(json.dumps(record))
        return record

    def run(self):
        """Play to completion. Returns a summary dict."""
        # Hard guardrail: never loop more than attempt_limit + 1 times, even
        # if something upstream misbehaves.
        max_iterations = self.attempt_limit + 1
        anomaly = None

        for _ in range(max_iterations):
            try:
                record = self.step()
            except AgentAnomaly as exc:
                anomaly = str(exc)
                self.status = "anomaly"
                break

            if record["outcome"] == "Win":
                break
            if self.attempts >= self.attempt_limit:
                self.status = "lost"
                break

        summary = {
            "difficulty": self.difficulty,
            "secret": self.secret,
            "status": self.status,
            "attempts": self.attempts,
            "attempt_limit": self.attempt_limit,
            "score": self.score,
            "history": self.history,
            "trace": self.trace,
            "anomaly": anomaly,
        }
        logger.info(json.dumps({"summary": summary}))
        return summary
