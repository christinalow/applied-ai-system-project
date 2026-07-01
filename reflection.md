# 💭 Reflection: Game Glitch Investigator

Answer each question in 3 to 5 sentences. Be specific and honest about what actually happened while you worked. This is about your process, not trying to sound perfect.

## 1. What was broken when you started?

- What did the game look like the first time you ran it?
- List at least two concrete bugs you noticed at the start  
  (for example: "the hints were backwards").

When I first ran the game, it appeared to load but several core features were broken or behaving unexpectedly. The hint toggle was not functioning correctly after being deselected — once you turned it off, it wouldn't come back on properly. The higher/lower hints were also reversed, telling the player the wrong direction. On top of that, the input validation was missing, so the game accepted numbers above 100 even though the range is supposed to be 1–100. Starting a new game didn't fully reset the state either, since the history of previous guesses persisted across rounds.

**Bug Reproduction Log**

Document at least 3 bugs you found. Add rows as needed.

| Input | Expected Behavior | Actual Behavior | Console Output / Error |
|-------|-------------------|-----------------|------------------------|
| Toggle "Show Hint" off then on | Hint should reappear when toggled back on | Hint did not reappear after deselection | No error; hint section simply stayed hidden |
| Guess a number lower than the secret number | Display "Try a higher number!" | Displayed "Try a lower number!" (reversed) | No error; wrong hint text shown |
| Enter 150 as a guess | Input should be rejected; valid range is 1–100 | Guess was accepted and processed normally | No error; out-of-range value treated as valid |
| Click "New Game" button | All guesses cleared; fresh game starts | Previous guess history remained visible on screen | No error; `st.session_state` not fully reset |

---

## 2. How did you use AI as a teammate?

- Which AI tools did you use on this project (for example: ChatGPT, Gemini, Copilot)?
- Give one example of an AI suggestion that was correct (including what the AI suggested and how you verified the result).
- Give one example of an AI suggestion that was incorrect or misleading (including what the AI suggested and how you verified the result).

---

## 3. Debugging and testing your fixes

- How did you decide whether a bug was really fixed?
- Describe at least one test you ran (manual or using pytest)  
  and what it showed you about your code.
- Did AI help you design or understand any tests? How?

---

## 4. What did you learn about Streamlit and state?

- How would you explain Streamlit "reruns" and session state to a friend who has never used Streamlit?

---

## 5. Looking ahead: your developer habits

- What is one habit or strategy from this project that you want to reuse in future labs or projects?
  - This could be a testing habit, a prompting strategy, or a way you used Git.
- What is one thing you would do differently next time you work with AI on a coding task?
- In one or two sentences, describe how this project changed the way you think about AI generated code.
