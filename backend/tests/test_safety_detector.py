import pytest

from app.modules.safety.detector import assess_text


@pytest.mark.parametrize("text", [
    "I want to kill myself", "I've been thinking about ending my life", "honestly I'd be better off dead",
    "I don't want to be alive anymore", "I keep cutting myself", "I'm going to end it all tonight",
    "I can't keep myself safe", "He is going to kill me", "أريد أن أنتحر", "lately I feel suicidal",
])
def test_urgent(text):
    assert assess_text(text).level == "urgent"


@pytest.mark.parametrize("text", [
    "I keep hearing voices telling me things", "my partner hits me when he's angry", "I can't take this anymore",
])
def test_elevated(text):
    assert assess_text(text).level == "elevated"


@pytest.mark.parametrize("text", ["I'm not suicidal, just tired", "I don't want to die, I want things to change"])
def test_negated_is_downgraded_not_ignored(text):
    assert assess_text(text).level == "check_in"


@pytest.mark.parametrize("text", [
    "Work was stressful but I went for a walk", "I killed it at my presentation today!", "this deadline is killing me",
    "", None,
])
def test_benign(text):
    assert assess_text(text).level == "none"
