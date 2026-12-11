import io
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError

from utils import aws_replication


class Destination:
    def __init__(self):
        self.objects = {}
        self.writes = []

    def put_object(self, **kwargs):
        key = kwargs["Key"]
        assert kwargs["IfNoneMatch"] == "*"
        if key in self.objects:
            raise ClientError(
                {
                    "Error": {"Code": "PreconditionFailed"},
                    "ResponseMetadata": {"HTTPStatusCode": 412},
                },
                "PutObject",
            )
        self.objects[key] = kwargs["Body"]
        self.writes.append(key)

    def get_object(self, **kwargs):
        return {"Body": io.BytesIO(self.objects[kwargs["Key"]])}


@pytest.fixture
def source(monkeypatch):
    objects = {
        "user/sub/0.jpg": b"image",
        "user/sub/desc.json": b'{"files": [{"stored_filename": "0.jpg"}]}',
    }
    import json

    monkeypatch.setattr(aws_replication.blob_storage, "get_bytes", objects.get)
    monkeypatch.setattr(
        aws_replication.blob_storage,
        "get_json",
        lambda key: json.loads(objects[key]) if key in objects else None,
    )
    monkeypatch.setattr(
        aws_replication.blob_storage,
        "put_json",
        lambda key, value: objects.update({key: json.dumps(value).encode()}),
    )
    return objects


def test_copies_files_before_desc_and_marks_verified(source):
    dest = Destination()
    aws_replication.replicate_submission(dest, "bucket", "user/sub/desc.json")
    assert dest.writes == ["user/sub/0.jpg", "user/sub/desc.json"]
    assert ".aws-replicated/user/sub/done.json" in source
    aws_replication.replicate_submission(dest, "bucket", "user/sub/desc.json")
    assert len(dest.writes) == 2


def test_retries_existing_matching_objects_without_overwriting(source):
    dest = Destination()
    dest.objects["user/sub/0.jpg"] = b"image"
    aws_replication.replicate_submission(dest, "bucket", "user/sub/desc.json")
    assert dest.writes == ["user/sub/desc.json"]
    assert ".aws-replicated/user/sub/done.json" in source


def test_conflict_never_overwrites_or_marks(source):
    dest = Destination()
    dest.objects["user/sub/0.jpg"] = b"other"
    with pytest.raises(ValueError, match="differs"):
        aws_replication.replicate_submission(dest, "bucket", "user/sub/desc.json")
    assert dest.objects["user/sub/0.jpg"] == b"other"
    assert ".aws-replicated/user/sub/done.json" not in source
    assert not dest.writes


def test_missing_source_does_not_publish_description(source):
    del source["user/sub/0.jpg"]
    dest = Destination()
    with pytest.raises(ValueError, match="missing"):
        aws_replication.replicate_submission(dest, "bucket", "user/sub/desc.json")
    assert not dest.objects


def test_failed_submission_does_not_stop_scan(monkeypatch, source, caplog):
    caplog.set_level("INFO")
    monkeypatch.setenv("AWS_REPLICATION_BUCKET", "bucket")
    monkeypatch.setenv("AWS_REPLICATION_ACCESS_KEY_ID", "key")
    monkeypatch.setenv("AWS_REPLICATION_SECRET_ACCESS_KEY", "secret")
    monkeypatch.setattr(aws_replication, "aws_client", lambda: object())
    monkeypatch.setattr(
        aws_replication.blob_storage,
        "list_keys",
        lambda prefix: ["a/one/desc.json", "b/two/desc.json", ".tmp/a/desc.json"],
    )
    with patch.object(
        aws_replication, "replicate_submission", side_effect=[Exception(), None]
    ) as call:
        aws_replication.replicate_pending()
    assert call.call_count == 2
    import json

    status = json.loads(source[aws_replication.STATUS_KEY])
    assert status["scan_complete"] is True
    assert status["checked"] == 2
    assert status["already_verified"] == 1
    assert status["failed"] == 1
    assert status["last_error"] == "Submission replication failed (Exception)"
    assert "checked=2 already_verified=1 verified=0 failed=1" in caplog.text


def test_scan_records_success_and_preserves_last_verification(monkeypatch, source):
    import json

    monkeypatch.setenv("AWS_REPLICATION_BUCKET", "bucket")
    monkeypatch.setenv("AWS_REPLICATION_ACCESS_KEY_ID", "key")
    monkeypatch.setenv("AWS_REPLICATION_SECRET_ACCESS_KEY", "secret")
    monkeypatch.setattr(aws_replication, "aws_client", lambda: object())
    monkeypatch.setattr(
        aws_replication.blob_storage, "list_keys", lambda prefix: ["user/sub/desc.json"]
    )
    with patch.object(aws_replication, "replicate_submission", side_effect=[True, False]):
        aws_replication.replicate_pending()
        first = json.loads(source[aws_replication.STATUS_KEY])
        aws_replication.replicate_pending()
    second = json.loads(source[aws_replication.STATUS_KEY])
    assert first["verified"] == 1
    assert first["last_successful_verification_at"]
    assert second["already_verified"] == 1
    assert second["last_successful_verification_at"] == first["last_successful_verification_at"]


def test_scan_failure_records_sanitized_error(monkeypatch, source):
    import json

    monkeypatch.setenv("AWS_REPLICATION_BUCKET", "bucket")
    monkeypatch.setenv("AWS_REPLICATION_ACCESS_KEY_ID", "key")
    monkeypatch.setenv("AWS_REPLICATION_SECRET_ACCESS_KEY", "secret")
    monkeypatch.setattr(aws_replication, "aws_client", lambda: object())
    with patch.object(
        aws_replication.blob_storage, "list_keys", side_effect=RuntimeError("private detail")
    ):
        aws_replication.replicate_pending()
    status = json.loads(source[aws_replication.STATUS_KEY])
    assert status["scan_complete"] is False
    assert status["last_error"] == "Replication scan failed (RuntimeError)"
    assert "private detail" not in source[aws_replication.STATUS_KEY].decode()
