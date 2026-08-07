"""
S3-backed object storage.

Submissions live under {user_uuid}/{submission_uuid}/, mirroring the directory
layout the app used when it wrote to local disk.
"""
import json
import os
from functools import lru_cache
from typing import Any, BinaryIO

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

# The gateway answers reads for missing objects with either of these, since it
# will not confirm to a scoped caller that an object is absent.
_MISSING = {"NoSuchKey", "NotFound", "404", "AccessDenied"}


@lru_cache(maxsize=1)
def client():
    return boto3.client(
        "s3",
        endpoint_url=os.environ["S3_ENDPOINT"],
        aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"],
        region_name=os.environ.get("S3_REGION", "us-east-1"),
        # The gateway rejects UploadPart requests carrying the CRC32 checksum
        # that botocore adds by default, which breaks every multipart upload.
        config=Config(request_checksum_calculation="when_required"),
    )


def bucket() -> str:
    return os.environ["S3_BUCKET"]


def put_bytes(key: str, data: bytes) -> None:
    client().put_object(Bucket=bucket(), Key=key, Body=data)


def put_fileobj(key: str, fileobj: BinaryIO) -> None:
    client().upload_fileobj(fileobj, bucket(), key)


def get_bytes(key: str) -> bytes | None:
    try:
        return client().get_object(Bucket=bucket(), Key=key)["Body"].read()
    except ClientError as e:
        if e.response["Error"]["Code"] in _MISSING:
            return None
        raise


def put_json(key: str, obj: Any) -> None:
    put_bytes(key, json.dumps(obj, indent=2, ensure_ascii=False).encode("utf-8"))


def get_json(key: str) -> Any | None:
    raw = get_bytes(key)
    return json.loads(raw.decode("utf-8")) if raw is not None else None


def copy(src_key: str, dest_key: str) -> None:
    client().copy_object(
        Bucket=bucket(), Key=dest_key, CopySource={"Bucket": bucket(), "Key": src_key}
    )


def delete(key: str) -> None:
    client().delete_object(Bucket=bucket(), Key=key)


def list_keys(prefix: str) -> list[str]:
    keys = []
    paginator = client().get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket(), Prefix=prefix):
        keys.extend(o["Key"] for o in page.get("Contents", []))
    return keys


def list_objects(prefix: str) -> list[dict[str, Any]]:
    """List objects under a prefix as {"Key", "LastModified", "Size"} dicts."""
    objects = []
    paginator = client().get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket(), Prefix=prefix):
        objects.extend(page.get("Contents", []))
    return objects


def prefix_exists(prefix: str) -> bool:
    resp = client().list_objects_v2(Bucket=bucket(), Prefix=prefix, MaxKeys=1)
    return resp.get("KeyCount", 0) > 0
