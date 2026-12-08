from pricewatch.run import clean, run_once

NUMBER = "1234" * 3


def test_clean_replaces_a_twelve_digit_number():
    text = f"arn:aws:dynamodb:us-east-1:{NUMBER}:table/x"
    assert clean(text) == "arn:aws:dynamodb:us-east-1:ACCOUNT:table/x"


def test_clean_leaves_longer_numbers_alone():
    text = "id " + NUMBER + "5"
    assert clean(text) == text


def test_run_once_returns_cleaned_problems():
    entries = [{"id": "app/" + NUMBER, "name": "G"}]
    result = run_once(entries, lambda ids: {}, None, None, None, (61,))
    assert result["problems"] == ["unresolved: app/ACCOUNT"]
