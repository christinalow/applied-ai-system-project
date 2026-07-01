# 🎮 Game Glitch Investigator: The Impossible Guesser

## 🚨 The Situation

You asked an AI to build a simple "Number Guessing Game" using Streamlit.
It wrote the code, ran away, and now the game is unplayable. 

- You can't win.
- The hints lie to you.
- The secret number seems to have commitment issues.

## 🛠️ Setup

1. Install dependencies: `pip install -r requirements.txt`
2. Run the broken app: `python -m streamlit run app.py`

## 🕵️‍♂️ Your Mission

1. **Play the game.** Open the "Developer Debug Info" tab in the app to see the secret number. Try to win.
2. **Find the State Bug.** Why does the secret number change every time you click "Submit"? Ask ChatGPT: *"How do I keep a variable from resetting in Streamlit when I click a button?"*
3. **Fix the Logic.** The hints ("Higher/Lower") are wrong. Fix them.
4. **Refactor & Test.** - Move the logic into `logic_utils.py`.
   - Run `pytest` in your terminal.
   - Keep fixing until all tests pass!

## 📝 Document Your Experience

- [x] Describe the game's purpose.
- [x] Detail which bugs you found.
- [x] Explain what fixes you applied.

**Purpose:** This is a Streamlit number-guessing game. The app picks a secret number within a range set by the chosen difficulty (Easy 1-20, Normal 1-100, Hard 1-50), and the player submits guesses until they either guess correctly or run out of attempts, with a running score and "higher/lower" hints along the way.

**Bugs found:**
- The "Too High"/"Too Low" hint text was swapped, telling the player to go the wrong direction.
- The game accepted out-of-range guesses (e.g. 150 on a 1-100 range) instead of rejecting them.
- Invalid/out-of-range guesses still counted as an attempt.
- `attempts` was initialized to 1 instead of 0, so the first submit already looked like attempt #2.
- The hint only appeared after a second click of "Submit Guess," because the hint was rendered before it was computed for that run.
- Toggling "Show hint" off and back on didn't restore the last hint.
- "New Game" didn't fully reset state — score, status, and guess history carried over into the new round.
- Switching difficulty mid-game kept the old secret number, which could fall outside the newly selected range.

**Fixes applied:**
- Swapped the hint messages in `check_guess` so "Too High" says go lower and "Too Low" says go higher.
- Added a range check in `parse_guess` using the current difficulty's low/high bounds, and moved the `attempts` increment to only happen after a guess passes validation.
- Fixed the `attempts` initial value to 0.
- Stored the last hint message in `st.session_state.last_message` and moved the `st.warning(...)` call to run after the guess is scored, gated on the "Show hint" checkbox, so it displays immediately and persists across toggles.
- Reset `score`, `status`, `history`, `secret`, and `last_message` on both "New Game" and on difficulty change.
- Refactored the game logic (`get_range_for_difficulty`, `parse_guess`, `check_guess`, `update_score`) out of `app.py` and into `logic_utils.py`, and added/updated pytest tests, including a Streamlit `AppTest` regression test for the hint-timing bug.

## 📸 Demo Walkthrough

Sample game on Normal difficulty (range 1-100, secret number is 55):

1. App loads with a fresh game: attempts left shows 8, score is 0, and the "Show hint" checkbox is on.
2. User enters `40` and clicks "Submit Guess" → game immediately shows "📈 Go HIGHER!" and attempts left drops to 7.
3. User enters `150` (out of range) and clicks "Submit Guess" → game shows "Enter a number between 1 and 100" and attempts left stays at 7, since an invalid guess doesn't count as an attempt.
4. User enters `70` and clicks "Submit Guess" → game shows "📉 Go LOWER!", attempts left drops to 6, and the score updates based on the outcome.
5. User unchecks "Show hint" then checks it again → the last hint ("📉 Go LOWER!") reappears instead of staying hidden.
6. User enters `55` and clicks "Submit Guess" → game shows "🎉 Correct!", balloons animation plays, and a final message reports the secret number and final score.
7. User switches the difficulty dropdown to "Easy" → the game immediately starts a new round with a fresh secret number in the 1-20 range, and attempts/score/history reset to zero.
8. User clicks "New Game 🔁" → a new secret number is generated, attempts/score/history reset, and the game returns to "playing" status.

**Screenshot** *(optional)*: <!-- Insert a screenshot of your fixed, winning game here -->

## 🧪 Test Results

```
# Paste your pytest output here, e.g.:
# pytest tests/
# ========================= X passed in 0.XXs =========================
```

## 🚀 Stretch Features

- [ ] [If you choose to complete Challenge 4, describe the Enhanced UI changes here — a screenshot is optional]
