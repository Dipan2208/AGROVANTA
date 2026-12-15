from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from knowledge_base.kcc.storage import (
    BATCH_SIZE,
    DEFAULT_DATABASE,
    MAX_PILOT_RECORDS,
    ingest_jsonl,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Ingest a bounded KCC-Pairs training JSONL sample into the local "
            "lexical retrieval index. This command never downloads data."
        )
    )
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--rejected-log", type=Path)
    parser.add_argument(
        "--max-records",
        type=int,
        default=MAX_PILOT_RECORDS,
        help=f"Process at most N training lines (maximum: {MAX_PILOT_RECORDS}).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=BATCH_SIZE,
        help=f"Commit inserted records in batches (default: {BATCH_SIZE}).",
    )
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
    rejected_log = args.rejected_log or args.database.with_suffix(".rejected.jsonl")
    result = ingest_jsonl(
        args.input,
        args.database,
        rejected_log,
        limit=args.max_records,
        batch_size=args.batch_size,
        access_approved=args.access_approved,
        license_accepted=args.accept_non_commercial_license,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
