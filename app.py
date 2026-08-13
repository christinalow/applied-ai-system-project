import random
import pandas as pd
import streamlit as st

#FIX: Refactored get_range_for_difficulty/parse_guess/check_guess/update_score
# out of app.py and into logic_utils.py (AI proposed the split, I reviewed the
# diff and confirmed app.py still imported/called them correctly).
from logic_utils import (
    get_range_for_difficulty,
    parse_guess,
    check_guess,
    update_score,
)
from agent import AutoPlayerAgent

st.set_page_config(page_title="Glitchy Guesser", page_icon="🎮")

st.title("🎮 Game Glitch Investigator")
st.caption("An AI-generated guessing game. Something is off.")

st.sidebar.header("Settings")

difficulty = st.sidebar.selectbox(
    "Difficulty",
    ["Easy", "Normal", "Hard"],
    index=1,
)

attempt_limit_map = {
    "Easy": 6,
    "Normal": 8,
    #FIX: Hard's range (1-50) needs ceil(log2(50)) = 6 guesses to guarantee a
    # binary-search win, but the limit was set to 5. The auto-play reliability
    # harness (tests/test_agent_reliability.py) caught this by surfacing a
    # non-zero loss rate on Hard even though the agent's strategy is optimal;
    # bumped to 6 so a perfect player can always win within the limit.
    "Hard": 6,
}
attempt_limit = attempt_limit_map[difficulty]

low, high = get_range_for_difficulty(difficulty)

st.sidebar.caption(f"Range: {low} to {high}")
st.sidebar.caption(f"Attempts allowed: {attempt_limit}")

tab_manual, tab_auto = st.tabs(["🎮 Manual Play", "🤖 Auto-Play (Agentic AI)"])

with tab_manual:
    if "secret" not in st.session_state:
        st.session_state.secret = random.randint(low, high)

    #FIX: attempts used to start at 1 instead of 0, so the first submit already
    # looked like attempt #2. Caught by manually watching "Attempts left" after
    # a single guess.
    if "attempts" not in st.session_state:
        st.session_state.attempts = 0

    if "score" not in st.session_state:
        st.session_state.score = 0

    if "status" not in st.session_state:
        st.session_state.status = "playing"

    if "history" not in st.session_state:
        st.session_state.history = []

    if "last_message" not in st.session_state:
        st.session_state.last_message = None

    #FIX: switching difficulty in the sidebar kept the old secret number, so a
    # secret from "Normal" (1-100) could stay above the "Easy" (1-20) range and
    # never be guessable. AI suggested tracking the last-seen difficulty in
    # session_state and starting a fresh round whenever it changes; verified by
    # switching from Normal to Easy mid-game and confirming the secret/attempts/
    # history/score all reset instead of carrying over.
    if st.session_state.get("last_difficulty") != difficulty:
        st.session_state.last_difficulty = difficulty
        st.session_state.secret = random.randint(low, high)
        st.session_state.attempts = 0
        st.session_state.score = 0
        st.session_state.status = "playing"
        st.session_state.history = []
        st.session_state.last_message = None

    st.subheader("Make a guess")

    st.info(
        f"Guess a number between {low} and {high}. "
        f"Attempts left: {attempt_limit - st.session_state.attempts}"
    )

    with st.expander("Developer Debug Info"):
        st.write("Secret:", st.session_state.secret)
        st.write("Attempts:", st.session_state.attempts)
        st.write("Score:", st.session_state.score)
        st.write("Difficulty:", difficulty)
        st.write("History:", st.session_state.history)

    raw_guess = st.text_input(
        "Enter your guess:",
        key=f"guess_input_{difficulty}"
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        submit = st.button("Submit Guess 🚀")
    with col2:
        new_game = st.button("New Game 🔁")
    with col3:
        show_hint = st.checkbox("Show hint", value=True)

    #FIX: New Game only reset attempts/secret before; score, status, history, and
    # last_message carried over into the new round. AI suggested resetting every
    # session_state key touched by a round; I verified by starting a new game
    # after a win and confirming score/history/status all cleared.
    if new_game:
        st.session_state.attempts = 0
        st.session_state.secret = random.randint(low, high)
        st.session_state.score = 0
        st.session_state.status = "playing"
        st.session_state.history = []
        st.session_state.last_message = None
        st.success("New game started.")
        st.rerun()

    if st.session_state.status != "playing":
        if st.session_state.status == "won":
            st.success("You already won. Start a new game to play again.")
        else:
            st.error("Game over. Start a new game to try again.")
        st.stop()

    #FIX: attempts used to increment before validation, so an out-of-range or
    # non-numeric guess still burned an attempt. Moved the increment inside the
    # "ok" branch; verified by entering "abc" and 150 and watching "Attempts
    # left" stay unchanged.
    if submit:
        ok, guess_int, err = parse_guess(raw_guess, low, high)

        if not ok:
            st.error(err)
        else:
            st.session_state.attempts += 1
            st.session_state.history.append(guess_int)

            if st.session_state.attempts % 2 == 0:
                secret = str(st.session_state.secret)
            else:
                secret = st.session_state.secret

            outcome, message = check_guess(guess_int, secret)
            st.session_state.last_message = message

            st.session_state.score = update_score(
                current_score=st.session_state.score,
                outcome=outcome,
                attempt_number=st.session_state.attempts,
            )

            if outcome == "Win":
                st.balloons()
                st.session_state.status = "won"
                st.success(
                    f"You won! The secret was {st.session_state.secret}. "
                    f"Final score: {st.session_state.score}"
                )
            else:
                if st.session_state.attempts >= attempt_limit:
                    st.session_state.status = "lost"
                    st.error(
                        f"Out of attempts! "
                        f"The secret was {st.session_state.secret}. "
                        f"Score: {st.session_state.score}"
                    )

    #FIX: this warning used to be rendered above the "if submit:" block, so it
    # displayed last_message from BEFORE the current guess was scored, meaning
    # the hint lagged one rerun behind. Moved it after scoring; verified by
    # submitting one guess and seeing the hint appear immediately instead of
    # needing a second click. Also persisted last_message in session_state so
    # toggling "Show hint" off/on redisplays it without resubmitting (AI's first
    # suggestion was to just call st.warning(message) inline in the submit
    # branch, which is what caused the checkbox-toggle bug in the first place).
    if show_hint and st.session_state.last_message:
        st.warning(st.session_state.last_message)

    st.divider()
    st.caption("Built by an AI that claims this code is production-ready.")

with tab_auto:
    st.subheader("🤖 Autonomous Agent Player")
    st.caption(
        "This agent PLANS a guess (binary search midpoint), ACTS by submitting "
        "it through the same `logic_utils` the manual game uses, then CHECKS "
        "its own work by verifying the hint is consistent with its search "
        "window before narrowing it and planning again."
    )

    if st.button("▶️ Run Auto-Play"):
        secret = random.randint(low, high)
        agent = AutoPlayerAgent(
            low=low,
            high=high,
            attempt_limit=attempt_limit,
            secret=secret,
            difficulty=difficulty,
        )
        summary = agent.run()
        st.session_state.last_agent_summary = summary

    summary = st.session_state.get("last_agent_summary")
    if summary:
        if summary["status"] == "won":
            st.success(
                f"Agent won in {summary['attempts']} attempts. "
                f"Secret was {summary['secret']}. Score: {summary['score']}"
            )
        elif summary["status"] == "anomaly":
            st.error(f"Guardrail triggered — run halted. Reason: {summary['anomaly']}")
        else:
            st.error(
                f"Agent ran out of attempts. Secret was {summary['secret']}. "
                f"Score: {summary['score']}"
            )

        st.write("**Reasoning trace:**")
        st.dataframe(pd.DataFrame(summary["trace"]), use_container_width=True)
        st.caption("Full run history is also appended to logs/agent_runs.jsonl")
