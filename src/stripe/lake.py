"""CSV files stored in the data lake."""

import csv
import io
import logging
from datetime import date

from botocore.client import BaseClient

logger = logging.getLogger(__name__)


def transactions_key(layer: str, day: date) -> str:
    """Return the key of a day's transactions file in a lake layer."""
    return f"{layer}/transactions/date={day.isoformat()}/transactions.csv"


def to_csv(rows: list[dict[str, str]]) -> str:
    """Serialize rows as CSV text, header first."""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def from_csv(text: str) -> list[dict[str, str]]:
    """Parse CSV text with a header into rows."""
    return list(csv.DictReader(io.StringIO(text)))


def write_csv(
    s3: BaseClient, bucket: str, key: str, rows: list[dict[str, str]]
) -> None:
    """Upload rows as a CSV object at `key`."""
    s3.put_object(
        Bucket=bucket,
        Key=key,
        Body=to_csv(rows).encode("utf-8"),
        ContentType="text/csv",
    )
    logger.info("%s : %d lignes envoyées", key, len(rows))


def read_csv(s3: BaseClient, bucket: str, key: str) -> list[dict[str, str]]:
    """Download a CSV object and return its rows."""
    body = s3.get_object(Bucket=bucket, Key=key)["Body"].read()
    return from_csv(body.decode("utf-8"))
