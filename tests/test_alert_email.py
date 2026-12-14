from pricewatch.alert_email import format_email


def alert(name="Hades", shop="Epic Game Store", price=845, regular=3250, low=812, cut=74, url="https://example.com/d?tag=keep"):
    return {
        "name": name,
        "shop": shop,
        "currency": "CAD",
        "price_cents": price,
        "regular_cents": regular,
        "store_low_cents": low,
        "cut": cut,
        "url": url,
    }


def test_subject_counts_games_not_stores():
    subject, _ = format_email([alert(shop="Epic Game Store"), alert(shop="Steam")], 30)
    assert subject == "price-watch: 1 game at a good price"


def test_subject_is_plural_for_several_games():
    subject, _ = format_email([alert("Hades"), alert("Firewatch")], 30)
    assert subject == "price-watch: 2 games at a good price"


def test_body_shows_prices_with_two_decimals_and_the_exact_url():
    _, body = format_email([alert()], 30)
    assert "Epic Game Store: 8.45 CAD (regular 32.50 CAD, 74% off). Lowest ever on Epic Game Store: 8.12 CAD." in body
    assert "https://example.com/d?tag=keep" in body


def test_game_name_appears_once_for_several_stores():
    _, body = format_email([alert(shop="Epic Game Store"), alert(shop="Steam")], 30)
    assert body.count("Hades") == 1
    assert "Epic Game Store:" in body
    assert "Steam:" in body


def test_body_states_the_margin_and_credits_itad():
    _, body = format_email([alert()], 30)
    assert "within 30%" in body
    assert "IsThereAnyDeal" in body


def test_key_store_is_labelled_with_its_platform():
    a = alert(shop="Fanatical")
    a["key_for"] = "Steam"
    _, body = format_email([a], 30)
    assert "Fanatical (Steam key): 8.45 CAD (regular 32.50 CAD, 74% off). Lowest ever on Fanatical: 8.12 CAD." in body


def test_regular_store_has_no_key_label():
    _, body = format_email([alert(shop="Steam")], 30)
    assert " key)" not in body
