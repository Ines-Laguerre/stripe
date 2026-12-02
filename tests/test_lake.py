from datetime import date

from stripe.lake import to_csv, transactions_key


def test_transactions_key_is_partitioned_by_day():
    key = transactions_key("raw", date(2026, 12, 1))
    assert key == "raw/transactions/date=2026-12-01/transactions.csv"


def test_to_csv_writes_header_then_rows():
    text = to_csv([{"a": "1", "b": "x"}, {"a": "2", "b": "y"}])
    assert text.splitlines() == ["a,b", "1,x", "2,y"]
