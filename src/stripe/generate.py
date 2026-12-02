"""Synthetic card transactions, with deliberate defects for the cleaning step."""

import random
from datetime import UTC, date, datetime, time, timedelta

FIELDS = [
    "transaction_id",
    "created_at",
    "amount",
    "currency",
    "payment_method",
    "card_token",
    "ip_address",
    "device_id",
    "status",
    "fraud_score",
    "merchant_id",
    "country",
]
CURRENCIES = ["EUR", "USD", "GBP", "SEK"]
PAYMENT_METHODS = ["card", "apple_pay", "google_pay"]
STATUSES = ["succeeded", "failed", "refunded"]
COUNTRIES = ["FR", "DE", "SE", "GB", "US"]
DOCUMENTATION_NETWORKS = ["192.0.2", "198.51.100", "203.0.113"]


def _transaction(rng: random.Random, index: int, day: date) -> dict[str, str]:
    midnight = datetime.combine(day, time(), tzinfo=UTC)
    return {
        "transaction_id": f"txn_{index:05d}",
        "created_at": (midnight + timedelta(seconds=rng.randrange(86400))).isoformat(),
        "amount": f"{rng.uniform(1, 500):.2f}",
        "currency": rng.choice(CURRENCIES),
        "payment_method": rng.choice(PAYMENT_METHODS),
        "card_token": f"tok_{rng.getrandbits(48):012x}",
        "ip_address": f"{rng.choice(DOCUMENTATION_NETWORKS)}.{rng.randrange(1, 255)}",
        "device_id": f"dev_{rng.randrange(1000):04d}",
        "status": rng.choice(STATUSES),
        "fraud_score": f"{rng.random():.3f}",
        "merchant_id": f"mch_{rng.randrange(50):03d}",
        "country": rng.choice(COUNTRIES),
    }


def generate_transactions(
    day: date, count: int = 100, seed: int = 42
) -> list[dict[str, str]]:
    """Return `count` fake transactions for `day`, three of them defective."""
    rng = random.Random(seed)
    rows = [_transaction(rng, i, day) for i in range(count - 1)]
    # Deliberate defects, removed by the cleaning step.
    rows.append(dict(rows[0]))
    rows[1]["amount"] = "-15.00"
    rows[2]["currency"] = ""
    return rows
