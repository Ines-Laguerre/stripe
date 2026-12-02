"""Command line entry point: deploy or destroy the data lake."""

import argparse
import logging
from datetime import date

import boto3
from botocore.client import BaseClient

from stripe.bucket import delete_bucket, deploy_bucket
from stripe.clean import clean_transactions
from stripe.config import LakeConfig, load_config
from stripe.generate import generate_transactions
from stripe.lake import read_csv, transactions_key, write_csv

logger = logging.getLogger(__name__)

# Fixed so that a rerun rewrites the same partition instead of adding one.
BATCH_DAY = date(2026, 12, 1)


def deploy_lake(s3: BaseClient, config: LakeConfig) -> None:
    """Create the bucket, load raw transactions, then write their clean version."""
    deploy_bucket(s3, config.bucket, config.region)
    raw_key = transactions_key("raw", BATCH_DAY)
    write_csv(s3, config.bucket, raw_key, generate_transactions(BATCH_DAY))
    kept, rejected = clean_transactions(read_csv(s3, config.bucket, raw_key))
    write_csv(s3, config.bucket, transactions_key("clean", BATCH_DAY), kept)
    details = ", ".join(f"{count} {reason}" for reason, count in rejected.items())
    logger.info("%d lignes rejetées : %s", rejected.total(), details)


def main() -> None:
    """Run the deploy or destroy command."""
    parser = argparse.ArgumentParser(prog="stripe", description="Lac de données S3")
    parser.add_argument("command", choices=["deploy", "destroy"])
    args = parser.parse_args()

    logging.basicConfig(format="%(message)s")
    logging.getLogger("stripe").setLevel(logging.INFO)

    config = load_config()
    s3 = boto3.client("s3", region_name=config.region)
    if args.command == "deploy":
        deploy_lake(s3, config)
    else:
        delete_bucket(s3, config.bucket)
