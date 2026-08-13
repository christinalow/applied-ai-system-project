"""Reliability testing for the agentic auto-player (agent.py).

Rather than testing a single guess, this simulates many full games per
difficulty and checks that the agent's binary-search strategy behaves
reliably: it should win every game within the attempt limit (since binary
search is a provably optimal strategy for this range size), and it should
never trip the anomaly guardrail on a well-behaved game.

This test suite is what originally caught the Hard-difficulty attempt_limit
bug: ceil(log2(50)) = 6 guesses are required to guarantee a win, but the
limit was set to 5, so the harness reported a 100% loss rate on Hard even
though the agent's strategy was optimal. That was a real design bug the
manual game's tests never exercised, since a human player was never forced
to play out every possible secret. Fixed in app.py by raising the limit to 6.
"""
import math

from agent import AutoPlayerAgent
from logic_utils import get_range_for_difficulty

ATTEMPT_LIMITS = {"Easy": 6, "Normal": 8, "Hard": 6}


def run_all_secrets(difficulty):
    """Play one game per possible secret in the difficulty's range."""
    low, high = get_range_for_difficulty(difficulty)
    attempt_limit = ATTEMPT_LIMITS[difficulty]

    summaries = []
    for secret in range(low, high + 1):
        agent = AutoPlayerAgent(
            low=low,
            high=high,
            attempt_limit=attempt_limit,
            secret=secret,
            difficulty=difficulty,
        )
        summaries.append(agent.run())
    return summaries


def test_binary_search_wins_every_game_on_all_difficulties():
    for difficulty in ["Easy", "Normal", "Hard"]:
        summaries = run_all_secrets(difficulty)
        wins = sum(1 for s in summaries if s["status"] == "won")
        anomalies = sum(1 for s in summaries if s["status"] == "anomaly")

        assert anomalies == 0, f"{difficulty}: guardrail tripped on {anomalies} games"
        assert wins == len(summaries), (
            f"{difficulty}: win rate {wins}/{len(summaries)} — "
            f"attempt_limit may be too low for this range"
        )


def test_attempt_limits_are_theoretically_sufficient():
    # Guardrail-of-the-guardrail: assert the configured limits satisfy the
    # information-theoretic minimum for binary search (ceil(log2(range))),
    # so this can never silently regress the way the Hard bug did.
    for difficulty, limit in ATTEMPT_LIMITS.items():
        low, high = get_range_for_difficulty(difficulty)
        span = high - low + 1
        min_required = math.ceil(math.log2(span))
        assert limit >= min_required, (
            f"{difficulty}: attempt_limit={limit} < required {min_required} "
            f"for range size {span}"
        )


def test_agent_reports_consistent_score_and_history_length():
    for difficulty in ["Easy", "Normal", "Hard"]:
        for summary in run_all_secrets(difficulty):
            assert len(summary["history"]) == summary["attempts"]
            assert summary["attempts"] <= summary["attempt_limit"]


def test_agent_halts_instead_of_looping_on_a_contradictory_hint():
    # Simulate a corrupted/adversarial game by wrapping check_guess so it
    # always claims "Too High" no matter what — the agent's self-check
    # should detect the contradiction against its shrinking window and halt
    # with an anomaly rather than looping until max_iterations silently.
    import agent as agent_module

    original_check_guess = agent_module.check_guess
    agent_module.check_guess = lambda guess, secret: ("Too High", "always too high")

    try:
        a = AutoPlayerAgent(low=1, high=100, attempt_limit=8, secret=50, difficulty="Normal")
        summary = a.run()
        assert summary["status"] == "anomaly"
        assert summary["anomaly"] is not None
        assert summary["attempts"] < a.attempt_limit + 1
    finally:
        agent_module.check_guess = original_check_guess
