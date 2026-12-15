from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from knowledge_base.kcc import stream_train


class _FakeResponse:
    def __init__(self, status_code: int, headers: dict[str, str], content: bytes) -> None:
        self.status_code = status_code
        self.headers = headers
        self.content = content
        self.closed = False

    def close(self) -> None:
        self.closed = True


class _FakeSession:
    def __init__(self, response: _FakeResponse) -> None:
        self.response = response
        self.request_headers: dict[str, str] | None = None

    def get(self, url: str, *, headers: dict[str, str], timeout: tuple[int, int]) -> _FakeResponse:
        self.request_headers = headers
        return self.response


class KCCStreamTests(unittest.TestCase):
    def test_range_reader_requires_exact_partial_content(self) -> None:
        content = b"abc"
        response = _FakeResponse(
            206,
            {"Content-Range": "bytes 0-2/9", "Content-Length": "3"},
            content,
        )
        session = _FakeSession(response)

        result = stream_train._read_range(session, "https://example.test/data", "token", 0, 2, 9)

        self.assertEqual(result, content)
        self.assertEqual(session.request_headers["Range"], "bytes=0-2")
        self.assertTrue(response.closed)

    def test_range_reader_stops_when_server_ignores_range(self) -> None:
        response = _FakeResponse(200, {}, b"")
        with self.assertRaisesRegex(RuntimeError, "Expected HTTP 206"):
            stream_train._read_range(
                _FakeSession(response),
                "https://example.test/data",
                "token",
                0,
                2,
                9,
            )
        self.assertTrue(response.closed)

    def test_staging_respects_record_limit_and_preserves_jsonl_bytes(self) -> None:
        lines = b'{"split":"train","id":"one"}\n{"split":"train","id":"two"}\n{"split":"train","id":"three"}\n'
        info = SimpleNamespace(
            sha="pinned-revision",
            siblings=[SimpleNamespace(rfilename=stream_train.TRAINING_FILE, size=len(lines))],
        )
        api = SimpleNamespace(
            whoami=lambda: {"name": "not reported"},
            dataset_info=lambda *args, **kwargs: info,
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            destination = Path(temp_dir) / "train.jsonl"
            with (
                patch.object(stream_train, "get_token", return_value="test-token"),
                patch.object(stream_train, "HfApi", return_value=api),
                patch.object(stream_train, "hf_hub_url", return_value="https://example.test/data"),
                patch.object(
                    stream_train,
                    "_read_range",
                    return_value=lines,
                ) as read_range,
            ):
                result = stream_train.stage_stratified_training_sample(
                    destination,
                    max_records=2,
                )

            expected = b"".join(lines.splitlines(keepends=True)[:2])
            self.assertEqual(destination.read_bytes(), expected)
            self.assertEqual(result["records_staged"], 2)
            self.assertEqual(result["dataset_revision"], "pinned-revision")
            self.assertEqual(read_range.call_count, 1)


if __name__ == "__main__":
    unittest.main()
