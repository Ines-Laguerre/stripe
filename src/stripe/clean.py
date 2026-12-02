"""Cleaning rules applied to raw transactions before analytics."""

from collections import Counter


def truncate_ip(ip: str) -> str:
    """Zero the last byte of an IPv4 address (data minimisation)."""
    return ip.rsplit(".", 1)[0] + ".0"


def clean_transactions(
    rows: list[dict[str, str]],
) -> tuple[list[dict[str, str]], Counter[str]]:
    """Drop duplicates and invalid rows, truncate IPs; count rejections by reason."""
    kept: list[dict[str, str]] = []
    kept_ids: set[str] = set()
    rejected: Counter[str] = Counter()
    for row in rows:
        if row["transaction_id"] in kept_ids:
            rejected["doublon"] += 1
        elif float(row["amount"]) <= 0:
            rejected["montant invalide"] += 1
        elif not row["currency"]:
            rejected["devise manquante"] += 1
        else:
            kept_ids.add(row["transaction_id"])
            kept.append({**row, "ip_address": truncate_ip(row["ip_address"])})
    return kept, rejected
