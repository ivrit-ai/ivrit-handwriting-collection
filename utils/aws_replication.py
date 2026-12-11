"""Replicate completed submissions to AWS without deleting the source."""
import asyncio
import hashlib
import logging
import os
import time
from datetime import UTC, datetime

import boto3
from botocore.exceptions import ClientError

from utils import blob_storage

logger = logging.getLogger(__name__)
MARKER_PREFIX = ".aws-replicated/"
STATUS_KEY = ".aws-replication-status.json"
INTERVAL_SECONDS = 300


def configured() -> bool:
    return all(
        os.environ.get(key)
        for key in (
            "AWS_REPLICATION_BUCKET",
            "AWS_REPLICATION_ACCESS_KEY_ID",
            "AWS_REPLICATION_SECRET_ACCESS_KEY",
        )
    )


def aws_client():
    return boto3.client(
        "s3",
        region_name=os.environ.get("AWS_REPLICATION_REGION", "eu-north-1"),
        aws_access_key_id=os.environ["AWS_REPLICATION_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["AWS_REPLICATION_SECRET_ACCESS_KEY"],
    )


def replicate_submission(client, bucket: str, desc_key: str) -> bool:
    """Copy and verify one submission; a marker makes retries inexpensive."""
    prefix = desc_key.removesuffix("desc.json")
    marker = f"{MARKER_PREFIX}{prefix}done.json"
    if blob_storage.get_bytes(marker) is not None:
        return False

    desc = blob_storage.get_json(desc_key)
    if not isinstance(desc, dict) or not isinstance(desc.get("files"), list):
        raise ValueError(f"Invalid submission metadata: {desc_key}")
    keys = []
    for item in desc["files"]:
        name = item["stored_filename"]
        if not isinstance(name, str) or not name or "/" in name or name in (".", ".."):
            raise ValueError(f"Invalid stored filename in {desc_key}")
        keys.append(prefix + name)
    keys.append(desc_key)  # desc.json is the completion signal for downstream consumers

    for key in keys:
        data = blob_storage.get_bytes(key)
        if data is None:
            raise ValueError(f"Source object missing: {key}")
        try:
            client.put_object(Bucket=bucket, Key=key, Body=data, IfNoneMatch="*")
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code")
            status = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
            if code not in ("PreconditionFailed", "412") and status != 412:
                raise
        # Verify both new and pre-existing objects. Never overwrite a conflict.
        body = client.get_object(Bucket=bucket, Key=key)["Body"]
        digest = hashlib.sha256()
        try:
            while chunk := body.read(1024 * 1024):
                digest.update(chunk)
        finally:
            body.close()
        if digest.digest() != hashlib.sha256(data).digest():
            raise ValueError(f"AWS object differs from source: {key}")

    blob_storage.put_json(marker, {"version": 1})
    logger.info("Replicated and verified submission %s", prefix)
    return True


def replicate_pending() -> None:
    """Find completed submissions and retry any without a verified marker."""
    if not configured():
        return
    started = time.monotonic()
    previous = blob_storage.get_json(STATUS_KEY) or {}
    status = {
        "version": 1,
        "scan_started_at": datetime.now(UTC).isoformat(),
        "last_completed_scan_at": previous.get("last_completed_scan_at"),
        "last_successful_verification_at": previous.get("last_successful_verification_at"),
        "checked": 0,
        "already_verified": 0,
        "verified": 0,
        "failed": 0,
        "last_error": None,
        "scan_complete": False,
    }
    try:
        client = aws_client()
        bucket = os.environ["AWS_REPLICATION_BUCKET"]
        for key in blob_storage.list_keys(""):
            parts = key.split("/")
            if len(parts) != 3 or parts[0].startswith(".") or parts[2] != "desc.json":
                continue
            status["checked"] += 1
            try:
                if replicate_submission(client, bucket, key):
                    status["verified"] += 1
                    status["last_successful_verification_at"] = datetime.now(UTC).isoformat()
                else:
                    status["already_verified"] += 1
            except Exception as exc:
                status["failed"] += 1
                status["last_error"] = f"Submission replication failed ({type(exc).__name__})"
                logger.exception("AWS replication failed for %s; will retry", key)
        status["scan_complete"] = True
        status["last_completed_scan_at"] = datetime.now(UTC).isoformat()
    except Exception as exc:
        status["last_error"] = f"Replication scan failed ({type(exc).__name__})"
        logger.exception("AWS replication scan failed; will retry")
    finally:
        status["duration_seconds"] = round(time.monotonic() - started, 2)
        logger.info(
            "AWS replication scan complete=%s checked=%s already_verified=%s "
            "verified=%s failed=%s duration_seconds=%s",
            status["scan_complete"],
            status["checked"],
            status["already_verified"],
            status["verified"],
            status["failed"],
            status["duration_seconds"],
        )
        blob_storage.put_json(STATUS_KEY, status)


async def replication_worker() -> None:
    """Reconcile immediately at startup and periodically thereafter."""
    if not configured():
        logger.warning("AWS replication disabled: destination settings are incomplete")
        return
    while True:
        try:
            await asyncio.to_thread(replicate_pending)
        except Exception:
            logger.exception("AWS replication scan failed; will retry")
        await asyncio.sleep(INTERVAL_SECONDS)
