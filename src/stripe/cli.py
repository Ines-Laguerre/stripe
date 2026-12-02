"""Command line entry point: deploy or destroy the data lake."""

import argparse
import logging

import boto3

from stripe.bucket import delete_bucket, deploy_bucket
from stripe.config import load_config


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
        deploy_bucket(s3, config.bucket, config.region)
    else:
        delete_bucket(s3, config.bucket)
