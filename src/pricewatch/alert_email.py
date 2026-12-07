from collections import defaultdict


def money(cents, currency):
    return f"{cents / 100:.2f} {currency}"


def format_email(alerts, margin_pct):
    by_game = defaultdict(list)
    for a in alerts:
        by_game[a["name"]].append(a)
    count = len(by_game)
    subject = f"price-watch: {count} {'game' if count == 1 else 'games'} at a good price"
    lines = []
    for name, deals in by_game.items():
        lines.append(name)
        for d in deals:
            lines.append(
                f"  {d['shop']}: {money(d['price_cents'], d['currency'])} "
                f"(regular {money(d['regular_cents'], d['currency'])}, {d['cut']}% off). "
                f"Lowest ever on {d['shop']}: {money(d['store_low_cents'], d['currency'])}."
            )
            lines.append(f"  {d['url']}")
        lines.append("")
    lines.append(f"Good price means within {margin_pct}% of that store's lowest price ever.")
    lines.append("Price data from IsThereAnyDeal: https://isthereanydeal.com/")
    return subject, "\n".join(lines)
