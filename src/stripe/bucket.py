"""S3 bucket creation, settings and deletion."""

import logging

from botocore.client import BaseClient
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)

PUBLIC_ACCESS_BLOCK = {
    "BlockPublicAcls": True,
    "IgnorePublicAcls": True,
    "BlockPublicPolicy": True,
    "RestrictPublicBuckets": True,
}
SSE_S3 = "AES256"


def bucket_exists(s3: BaseClient, bucket: str) -> bool:
    """Return True if the bucket exists and belongs to this account."""
    try:
        s3.head_bucket(Bucket=bucket)
    except ClientError as error:
        if error.response["Error"]["Code"] == "404":
            return False
        raise
    return True


def ensure_bucket(s3: BaseClient, bucket: str, region: str) -> None:
    """Create the bucket only if it does not exist yet."""
    if bucket_exists(s3, bucket):
        logger.info("Bucket %s existe déjà", bucket)
        return
    s3.create_bucket(
        Bucket=bucket,
        CreateBucketConfiguration={"LocationConstraint": region},
    )
    logger.info("Bucket %s créé (%s)", bucket, region)


def apply_settings(s3: BaseClient, bucket: str) -> None:
    """Enforce private access, SSE-S3 encryption and versioning."""
    s3.put_public_access_block(
        Bucket=bucket, PublicAccessBlockConfiguration=PUBLIC_ACCESS_BLOCK
    )
    s3.put_bucket_encryption(
        Bucket=bucket,
        ServerSideEncryptionConfiguration={
            "Rules": [{"ApplyServerSideEncryptionByDefault": {"SSEAlgorithm": SSE_S3}}]
        },
    )
    s3.put_bucket_versioning(
        Bucket=bucket, VersioningConfiguration={"Status": "Enabled"}
    )


def verify_settings(s3: BaseClient, bucket: str) -> None:
    """Read back each setting and fail if one is not as expected."""
    public = s3.get_public_access_block(Bucket=bucket)
    encryption = s3.get_bucket_encryption(Bucket=bucket)
    versioning = s3.get_bucket_versioning(Bucket=bucket)
    rule = encryption["ServerSideEncryptionConfiguration"]["Rules"][0]
    checks = {
        "Accès public bloqué": public["PublicAccessBlockConfiguration"]
        == PUBLIC_ACCESS_BLOCK,
        "Chiffrement SSE-S3": rule["ApplyServerSideEncryptionByDefault"]["SSEAlgorithm"]
        == SSE_S3,
        "Versioning activé": versioning.get("Status") == "Enabled",
    }
    for label, ok in checks.items():
        if not ok:
            raise RuntimeError(f"{label} : non conforme")
        logger.info("%s : vérifié", label)


def deploy_bucket(s3: BaseClient, bucket: str, region: str) -> None:
    """Create if needed, enforce and verify the bucket settings."""
    ensure_bucket(s3, bucket, region)
    apply_settings(s3, bucket)
    verify_settings(s3, bucket)
