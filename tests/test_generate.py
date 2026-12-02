from datetime import date

from stripe.generate import DOCUMENTATION_NETWORKS, FIELDS, generate_transactions

DAY = date(2026, 12, 1)


def test_same_seed_gives_same_rows():
    assert generate_transactions(DAY) == generate_transactions(DAY)


def test_rows_have_expected_fields():
    assert all(list(row) == FIELDS for row in generate_transactions(DAY))


def test_contains_exactly_three_defects():
    rows = generate_transactions(DAY)
    ids = [row["transaction_id"] for row in rows]
    assert len(rows) == 100
    assert len(ids) - len(set(ids)) == 1
    assert sum(float(row["amount"]) <= 0 for row in rows) == 1
    assert sum(row["currency"] == "" for row in rows) == 1


def test_ip_addresses_are_documentation_only():
    prefixes = tuple(f"{network}." for network in DOCUMENTATION_NETWORKS)
    assert all(
        row["ip_address"].startswith(prefixes) for row in generate_transactions(DAY)
    )
