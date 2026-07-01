from streamlit.testing.v1 import AppTest

from logic_utils import check_guess

def test_hint_shown_on_first_submit():
    # Regression test: the hint used to only appear on the SECOND submit
    # because app.py rendered the hint warning before computing it.
    at = AppTest.from_file("../app.py")
    at.run()

    at.checkbox[0].set_value(True)
    at.text_input[0].set_value("1")
    at.button[0].click().run()  # "Submit Guess" is the first button

    assert len(at.warning) == 1

def test_winning_guess():
    # If the secret is 50 and guess is 50, it should be a win
    outcome, _message = check_guess(50, 50)
    assert outcome == "Win"

def test_guess_too_high():
    # If secret is 50 and guess is 60, hint should be "Too High"
    outcome, _message = check_guess(60, 50)
    assert outcome == "Too High"

def test_guess_too_low():
    # If secret is 50 and guess is 40, hint should be "Too Low"
    outcome, _message = check_guess(40, 50)
    assert outcome == "Too Low"
