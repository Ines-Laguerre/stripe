"""Lake settings read from the environment."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class LakeConfig:
    bucket: str
    region: str


def load_config() -> LakeConfig:
    """Read the lake settings from environment variables."""
    return LakeConfig(
        bucket=os.environ["LAKE_BUCKET"],
        region=os.environ["LAKE_REGION"],
    )
