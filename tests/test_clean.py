from datetime import date

from stripe.clean import clean_transactions, truncate_ip
from stripe.generate import generate_transactions


def _row(tid="txn_1", amount="10.00", currency="EUR", ip="192.0.2.45"):
    return {
        "transaction_id": tid,
        "amount": amount,
        "currency": currency,
        "ip_address": ip,
    }


def test_truncate_ip_zeroes_last_byte():
    assert truncate_ip("192.0.2.45") == "192.0.2.0"


def test_duplicates_are_dropped():
    kept, rejected = clean_transactions([_row(), _row()])
    assert len(kept) == 1
    assert rejected == {"doublon": 1}


def test_non_positive_amounts_are_rejected():
    kept, rejected = clean_transactions(
        [_row(amount="-15.00"), _row(tid="txn_2", amount="0")]
    )
    assert kept == []
    assert rejected == {"montant invalide": 2}


def test_missing_currency_is_rejected():
    kept, rejected = clean_transactions([_row(currency="")])
    assert kept == []
    assert rejected == {"devise manquante": 1}


def test_ip_is_truncated_without_touching_raw_rows():
    raw = [_row()]
    kept, _ = clean_transactions(raw)
    assert kept[0]["ip_address"] == "192.0.2.0"
    assert raw[0]["ip_address"] == "192.0.2.45"


def test_generated_batch_keeps_97_rows():
    kept, rejected = clean_transactions(generate_transactions(date(2026, 12, 1)))
    assert len(kept) == 97
    assert rejected == {"doublon": 1, "montant invalide": 1, "devise manquante": 1}
