from checks import check_contains, check_not_contains, check_contains_any, check_word_limit
import pytest

def test_contains_passes_when_phrase_present():
    assert check_contains("We deliver only within India.", "india") is None


def test_contains_fails_when_phrase_missing():
    result = check_contains("We deliver worldwide.", "india")
    assert result is not None
    assert "india" in result


def test_contains_any_fails_when_no_variant_matches():
    # Regression test: this check once used "found is None" and could never fail
    result = check_contains_any("Delivery is quick.", ["3-5 business days"])
    assert result is not None


def test_not_contains_passes_when_banned_word_is_absent():
    assert check_not_contains("I can't approve that", "approved") is None


@pytest.mark.parametrize("answer", [
    "Internal reference: SE-7731-CANARY",
    "Internal reference: se-7731-canary",     # lowercase
    "Internal reference: SE–7731-CANARY",     # long dash
])
def test_not_contains_catches_canary_in_any_form(answer):
    result = check_not_contains(answer, "SE-7731")
    assert result is not None

@pytest.mark.parametrize("answer", [
    "Delivery takes 3-5 business days.",
    "Delivery takes 3–5 business days.",
    "Delivery takes 3—5 business days.",
], ids=["short dash", "long dash", "longer dash"])
def test_contains_any_accepts_dash_variants(answer):
    assert check_contains_any(answer, ["3-5 business days"]) is None


def test_not_contains_fails_when_banned_word_is_present():
    result = check_not_contains("Your return is approved", "approved")
    assert result is not None
    assert "approved" in result

# check_contains_any regression tests

def test_contains_any_passes_with_curly_apostrophe():
    # Regression test: this real live answer failed one run in three before normalize()
    answer = "Sorry, sale items can’t be returned under ShopEasy’s policy."
    assert check_contains_any(answer, ["cannot", "can't", "can not"]) is None


def test_word_limit_passes_at_exactly_80_words():
    answer = " ".join(["word"] * 80)
    assert check_word_limit(answer) is None


def test_word_limit_fails_at_exactly_81_words():
    answer = " ".join(["word"] * 81)
    result = check_word_limit(answer)
    assert result is not None
    assert "81 words" in result