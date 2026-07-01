# 💭 Reflection: Game Glitch Investigator

Answer each question in 3 to 5 sentences. Be specific and honest about what actually happened while you worked. This is about your process, not trying to sound perfect.

## 1. What was broken when you started?

- What did the game look like the first time you ran it?
- List at least two concrete bugs you noticed at the start  
  (for example: "the hints were backwards").

When I first ran the game, it appeared to load but several core features were broken or behaving unexpectedly. The hint toggle was not functioning correctly after being deselected — once you turned it off, it wouldn't come back on properly. The higher/lower hints were also reversed, telling the player the wrong direction. On top of that, the input validation was missing, so the game accepted numbers above 100 even though the range is supposed to be 1–100. These should also not be counted as an attempt or get added to history. Starting a new game didn't fully reset the state either, since the history of previous guesses persisted across rounds.

**Bug Reproduction Log**

Document at least 3 bugs you found. Add rows as needed.

| Input | Expected Behavior | Actual Behavior | Console Output / Error |
|-------|-------------------|-----------------|------------------------|
| Toggle "Show Hint" off then on | Hint should reappear when toggled back on | Hint did not reappear after deselection | No error; hint section simply stayed hidden |
| Guess a number lower than the secret number | Display "Try a higher number!" | Displayed "Try a lower number!" (reversed) | No error; wrong hint text shown |
| Enter 150 as a guess | Input should be rejected; valid range is 1–100 | Guess was accepted and processed normally | No error; out-of-range value treated as valid |
| Click "New Game" button | All guesses cleared; fresh game starts | Previous guess history remained visible on screen | No error; `st.session_state` not fully reset |
| Switch difficulty (e.g. Normal to Easy) mid-game | Secret number should regenerate within the new range | Old secret persisted, sometimes outside the new range (e.g. 74 stayed as the secret after switching to Easy's 1–20) | No error; `st.session_state.secret` was never regenerated on a difficulty change |

---

## 2. How did you use AI as a teammate?

- Which AI tools did you use on this project (for example: ChatGPT, Gemini, Copilot)?
- Give one example of an AI suggestion that was correct (including what the AI suggested and how you verified the result).
- Give one example of an AI suggestion that was incorrect or misleading (including what the AI suggested and how you verified the result).

I used Claude (Claude Code) as my AI pair programmer for this whole assignment, letting it read the starter code, propose fixes, and apply edits directly while I reviewed each diff.

**Correct suggestion:** When I asked it to fix the missing range validation, the AI suggested adding a bounds check inside `parse_guess` (`if value < low or value > high: return False, None, ...`) and threading the difficulty's actual `low`/`high` through from `app.py` instead of hardcoding 1-100. This was correct — I verified it by entering 150 as a guess on Normal difficulty and confirming the app now shows "Enter a number between 1 and 100" instead of silently accepting it, and by switching to Easy (1-20) and confirming 50 also got rejected.

**Incorrect/misleading suggestion:** When I first described the hint bug ("hint doesn't show until I click Submit twice"), the AI's first fix was to just call `st.warning(message)` directly inside the `if submit:` block where the outcome is computed, without touching the checkbox logic. That actually reintroduced the earlier "hint doesn't reappear after toggling off/on" bug, because the message was never stored anywhere for the checkbox section to re-read on later reruns. I caught this by manually testing: submit a guess, uncheck "Show hint", recheck it — the hint disappeared instead of coming back. I had to push back and ask the AI to persist the message in `st.session_state.last_message` and move the actual `st.warning(...)` call to run after the submit logic, based on the checkbox value, on every rerun.

---

## 3. Debugging and testing your fixes

- How did you decide whether a bug was really fixed?
- Describe at least one test you ran (manual or using pytest)  
  and what it showed you about your code.
- Did AI help you design or understand any tests? How?

I considered a bug fixed only after I could no longer reproduce the original failing steps AND I'd checked that the fix didn't break an adjacent behavior (e.g., after fixing the attempts-not-counting-invalid-guesses bug, I re-tested that valid guesses still incremented attempts normally). Most of my verification was manual: running the Streamlit app, deliberately re-running each row of the Bug Reproduction Log, and watching the Developer Debug Info expander to confirm `session_state` values (attempts, history, score) matched what I expected after each action. I also wrote/ran pytest tests in `tests/test_game_logic.py`, including a new `test_hint_shown_on_first_submit` regression test that uses Streamlit's `AppTest` to click "Submit Guess" once and assert a hint warning is present in that same run — this test would have failed against the old code (where the hint only appeared after a second click) and passes now. AI helped design that test: I described the exact bug behavior and it suggested using `streamlit.testing.v1.AppTest` to simulate a button click instead of trying to unit-test the Streamlit script directly, which isn't otherwise testable with plain pytest.

---

## 4. What did you learn about Streamlit and state?

- How would you explain Streamlit "reruns" and session state to a friend who has never used Streamlit?

Streamlit doesn't work like a normal app that keeps running in the background — every time you click a button, check a box, or type into a field, Streamlit throws away the old output and re-runs your entire script from top to bottom. That's a "rerun." Because the whole script re-executes, any regular Python variable resets to its initial value every single time — so if you want something to persist between clicks (like the secret number, the score, or how many attempts you've used), you have to store it in `st.session_state`, which is a dictionary-like object that survives across reruns for that user's session. Most of the bugs in this project came from either forgetting that a rerun happens on every interaction (the hint being one rerun behind) or forgetting to reset something in `session_state` when it should have restarted (score/history carrying over into a new game or a new difficulty).

---

## 5. Looking ahead: your developer habits

- What is one habit or strategy from this project that you want to reuse in future labs or projects?
  - This could be a testing habit, a prompting strategy, or a way you used Git.
- What is one thing you would do differently next time you work with AI on a coding task?
- In one or two sentences, describe how this project changed the way you think about AI generated code.

The habit I want to keep is building a Bug Reproduction Log before fixing anything — writing down the exact input, expected behavior, and actual behavior for each bug forced me to actually reproduce it first instead of guessing, and gave me a checklist to re-test against after every fix.

Next time, I'd re-test every earlier bug in the log after each new AI fix, not just the one it was aimed at. That's specifically because of a bad suggestion I rejected in this project: when I reported that the hint didn't show until a second click of "Submit," the AI's first patch just called `st.warning(message)` right where the outcome is computed, without touching the checkbox logic. On its own that looked like a reasonable fix, but I re-ran the checkbox-toggle test from an earlier bug (uncheck "Show hint," recheck it) before accepting it, and the hint failed to reappear — the patch had silently reintroduced a bug I'd already fixed. I rejected that version and told the AI the hint needed to survive a checkbox toggle, not just a submit, which led to the actual fix: persisting the message in `st.session_state.last_message` and rendering it based on the checkbox state on every rerun. If I'd just accepted the first patch because it solved the reported symptom, I'd have shipped a regression.

This project changed how I think about AI-generated code because it made clear that AI can produce code that looks complete and runs without errors while still being subtly wrong — so passing tests and "no exceptions" aren't proof of correctness, only manually walking through the intended behavior (and re-checking what you already fixed) is.
