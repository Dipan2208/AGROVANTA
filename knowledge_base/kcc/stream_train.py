from __future__ import annotations

import argparse
import json
import logging
import math
import re
import tempfile
from pathlib import Path
from typing import Any

import requests
from huggingface_hub import HfApi, get_token, hf_hub_url

from knowledge_base.kcc.storage import (
    BATCH_SIZE,
    DEFAULT_DATABASE,
    MAX_PILOT_RECORDS,
    ingest_jsonl,
)


LOGGER = logging.getLogger(__name__)
DATASET_ID = "judicialmind/KCC-Pairs"
TRAINING_FILE = "data/train.jsonl"
RANGE_WINDOW_BYTES = 256 * 1024
MAX_RANGE_BYTES = 32 * 1024 * 1024
DEFAULT_SAMPLE_WINDOWS = 102
CONTENT_RANGE = re.compile(r"bytes (\d+)-(\d+)/(\d+)")


def _training_file_info(api: HfApi) -> tuple[str, int]:
    api.whoami()
    info = api.dataset_info(DATASET_ID, revision="main", files_metadata=True)
    training_file = next(
        (item for item in info.siblings if item.rfilename == TRAINING_FILE),
        None,
    )
    size = getattr(training_file, "size", None)
    if not info.sha or not isinstance(size, int) or size <= 0:
        raise RuntimeError("Hugging Face did not return a pinned training-file size.")
    return info.sha, size


def _read_range(
    session: requests.Session,
    url: str,
    token: str,
    start: int,
    end: int,
    total_size: int,
) -> bytes:
    headers = {
        "Authorization": f"Bearer {token}",
        "Range": f"bytes={start}-{end}",
    }
    try:
        response = session.get(url, headers=headers, timeout=(15, 60))
    except requests.RequestException as exc:
        raise RuntimeError("Hugging Face byte-range request failed.") from exc
    try:
        if response.status_code != 206:
            raise RuntimeError(
                f"Expected HTTP 206 for a bounded range, received {response.status_code}."
            )
        content_range = CONTENT_RANGE.fullmatch(
            response.headers.get("Content-Range", "")
        )
        if not content_range:
            raise RuntimeError("Range response did not contain a valid Content-Range.")
        actual_start, actual_end, actual_size = map(int, content_range.groups())
        if (actual_start, actual_end, actual_size) != (start, end, total_size):
            raise RuntimeError("Range response did not match the requested file bytes.")
        expected_length = end - start + 1
        content_length = response.headers.get("Content-Length")
        if content_length is not None and int(content_length) != expected_length:
            raise RuntimeError("Range response had an unexpected Content-Length.")
        data = response.content
        if len(data) != expected_length:
            raise RuntimeError("Range response body length did not match its byte range.")
        return data
    finally:
        response.close()


def stage_stratified_training_sample(
    destination: Path,
    *,
    max_records: int = MAX_PILOT_RECORDS,
    max_range_bytes: int = MAX_RANGE_BYTES,
) -> dict[str, Any]:
    if not 1 <= max_records <= MAX_PILOT_RECORDS:
        raise ValueError(f"max_records must be between 1 and {MAX_PILOT_RECORDS}")
    if destination.name != "train.jsonl":
        raise ValueError("The staged training sample must be named train.jsonl.")

    token = get_token()
    if not token:
        raise PermissionError(
            "No cached Hugging Face credential is available; authenticate locally first."
        )
    api = HfApi(token=token)
    revision, total_size = _training_file_info(api)
    url = hf_hub_url(
        repo_id=DATASET_ID,
        filename=TRAINING_FILE,
        repo_type="dataset",
        revision=revision,
    )
    windows = min(
        DEFAULT_SAMPLE_WINDOWS,
        max(1, math.ceil(max_records / 99)),
    )
    records_per_window = math.ceil(max_records / windows)
    offsets = [
        round(index * (total_size - min(RANGE_WINDOW_BYTES, total_size - 1)) / (windows - 1))
        if windows > 1
        else 0
        for index in range(windows)
    ]
    bytes_read = 0
    records_staged = 0
    destination.parent.mkdir(parents=True, exist_ok=True)

    with requests.Session() as session, destination.open("wb") as staged:
        for window_index, start in enumerate(offsets):
            if records_staged >= max_records:
                break
            end = min(start + RANGE_WINDOW_BYTES - 1, total_size - 1)
            data = _read_range(session, url, token, start, end, total_size)
            bytes_read += len(data)
            if bytes_read > max_range_bytes:
                raise RuntimeError("Range sampling exceeded the configured transfer cap.")

            if window_index:
                first_newline = data.find(b"\n")
                if first_newline < 0:
                    continue
                data = data[first_newline + 1 :]

            window_records = 0
            lines = data.splitlines(keepends=True)
            for line_index, line in enumerate(lines):
                is_complete = line.endswith(b"\n")
                is_last_file_window = end == total_size - 1
                if not is_complete and not (
                    is_last_file_window and line_index == len(lines) - 1
                ):
                    continue
                staged.write(line if is_complete else line + b"\n")
                records_staged += 1
                window_records += 1
                if (
                    window_records >= records_per_window
                    or records_staged >= max_records
                ):
                    break

    return {
        "dataset_id": DATASET_ID,
        "training_file": TRAINING_FILE,
        "dataset_revision": revision,
        "training_file_size_bytes": total_size,
        "sampling_method": "systematic byte-stratified complete JSONL lines",
        "range_windows_requested": windows,
        "range_bytes_read": bytes_read,
        "records_staged": records_staged,
        "max_records": max_records,
        "transfer_cap_bytes": max_range_bytes,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Range-stream a bounded, byte-stratified sample from KCC-Pairs "
            "data/train.jsonl and ingest it locally."
        )
    )
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--rejected-log", type=Path)
    parser.add_argument("--max-records", type=int, default=MAX_PILOT_RECORDS)
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE)
    parser.add_argument(
        "--access-approved",
        action="store_true",
        required=True,
        help="Confirm that this account has approved dataset access.",
    )
    parser.add_argument(
        "--accept-non-commercial-license",
        action="store_true",
        required=True,
        help="Confirm CC BY-NC-SA 4.0 terms and non-commercial-only use.",
    )
    return parser


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    args = build_parser().parse_args()
    if not 1 <= args.batch_size <= MAX_PILOT_RECORDS:
        raise SystemExit(f"--batch-size must be between 1 and {MAX_PILOT_RECORDS}")
    rejected_log = args.rejected_log or args.database.with_suffix(".rejected.jsonl")
    with tempfile.TemporaryDirectory(prefix="agrovanta-kcc-pilot-") as directory:
        training_sample = Path(directory) / "train.jsonl"
        stream_info = stage_stratified_training_sample(
            training_sample,
            max_records=args.max_records,
        )
        ingestion_info = ingest_jsonl(
            training_sample,
            args.database,
            rejected_log,
            limit=args.max_records,
            batch_size=args.batch_size,
            access_approved=args.access_approved,
            license_accepted=args.accept_non_commercial_license,
            dataset_revision=stream_info["dataset_revision"],
        )
    print(json.dumps({"stream": stream_info, "ingestion": ingestion_info}, indent=2))


if __name__ == "__main__":
    main()
