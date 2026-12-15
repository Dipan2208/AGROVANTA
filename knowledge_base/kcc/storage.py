from __future__ import annotations

import hashlib
import json
import logging
import re
import sqlite3
import unicodedata
from collections import Counter
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from knowledge_base.kcc.safety import SAFETY_CLASSIFIER_VERSION, classify_safety


LOGGER = logging.getLogger(__name__)
SCHEMA_VERSION = "2"
DEFAULT_DATABASE = Path(__file__).resolve().parent / "data" / "kcc.sqlite3"
BATCH_SIZE = 500
MAX_PILOT_RECORDS = 10_000
METADATA_FIELDS = (
    "query_lang",
    "answer_lang",
    "state",
    "district",
    "district_lgd",
    "crop",
    "category",
    "query_type",
    "season",
    "year",
    "month",
    "dup_count",
    "qkey",
    "hard_negative",
)


class InvalidRecordError(ValueError):
    """Raised when a source line cannot be safely indexed."""


def _optional_text(record: dict[str, Any], field: str) -> str | None:
    value = record.get(field)
    if value is None or value == "":
        return None
    if isinstance(value, (str, int, float)) and not isinstance(value, bool):
        return str(value)
    raise InvalidRecordError(f"{field} must be a string, number, or null")


def _optional_integer(
    record: dict[str, Any],
    field: str,
    warnings: list[str],
) -> int | None:
    value = record.get(field)
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if isinstance(value, str) and re.fullmatch(r"[+-]?\d+", value.strip()):
        return int(value.strip())
    warnings.append(f"{field}_not_integer")
    return None


def _optional_boolean(record: dict[str, Any], field: str) -> bool:
    value = record.get(field)
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().casefold()
        if normalized == "true":
            return True
        if normalized == "false":
            return False
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    raise InvalidRecordError(f"{field} must be a boolean or a boolean-like value")


def _language_key(value: str | None) -> str | None:
    return value.strip().casefold() if value and value.strip() else None


def _question_key(question: str) -> str:
    normalized = unicodedata.normalize("NFKC", question).casefold()
    canonical = " ".join(normalized.split()).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def validate_pair(record: Any) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise InvalidRecordError("record must be a JSON object")

    for field in ("id", "query", "answer"):
        value = record.get(field)
        if not isinstance(value, str) or not value.strip():
            raise InvalidRecordError(f"{field} must be a non-empty string")

    if record.get("split") != "train":
        raise InvalidRecordError("only records marked split=train may be indexed")
    if record.get("kind") != "qa":
        raise InvalidRecordError("only question-answer records may be indexed")
    scrubbed = _optional_boolean(record, "scrubbed")
    if not scrubbed:
        raise InvalidRecordError("record is not confirmed as personally scrubbed")
    masked = _optional_boolean(record, "masked")

    warnings: list[str] = []
    normalized = dict(record)
    for field in (
        "query_lang",
        "answer_lang",
        "state",
        "district",
        "crop",
        "category",
        "query_type",
        "season",
        "qkey",
    ):
        normalized[field] = _optional_text(record, field)
    normalized["query_lang_key"] = _language_key(normalized["query_lang"])
    normalized["answer_lang_key"] = _language_key(normalized["answer_lang"])
    normalized["category_key"] = _language_key(normalized["category"])
    normalized["query_type_key"] = _language_key(normalized["query_type"])
    normalized["district_lgd"] = _optional_integer(record, "district_lgd", warnings)
    normalized["year"] = _optional_integer(record, "year", warnings)
    normalized["month"] = _optional_integer(record, "month", warnings)
    normalized["dup_count"] = _optional_integer(record, "dup_count", warnings)
    normalized["scrubbed"] = scrubbed
    normalized["masked"] = masked
    normalized["question_key"] = _question_key(record["query"])
    normalized["normalization_warnings"] = warnings
    normalized["safety_flags"] = classify_safety(record)
    return normalized


def initialize_database(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS metadata (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS kcc_pairs (
            id TEXT PRIMARY KEY,
            query TEXT NOT NULL,
            answer TEXT NOT NULL,
            query_lang TEXT,
            query_lang_key TEXT,
            answer_lang TEXT,
            answer_lang_key TEXT,
            state TEXT,
            state_key TEXT,
            district TEXT,
            district_key TEXT,
            district_lgd INTEGER,
            crop TEXT,
            crop_key TEXT,
            category TEXT,
            category_key TEXT,
            query_type TEXT,
            query_type_key TEXT,
            season TEXT,
            season_key TEXT,
            year INTEGER,
            month INTEGER,
            split TEXT NOT NULL CHECK (split = 'train'),
            scrubbed INTEGER NOT NULL CHECK (scrubbed = 1),
            masked INTEGER NOT NULL,
            dup_count INTEGER,
            qkey TEXT,
            question_key TEXT NOT NULL,
            raw_json TEXT NOT NULL,
            record_hash TEXT NOT NULL,
            source_snapshot TEXT NOT NULL,
            dataset_revision TEXT NOT NULL,
            retrieved_at TEXT NOT NULL,
            source_dataset TEXT NOT NULL,
            source_record_id TEXT NOT NULL,
            source_year INTEGER,
            source_state TEXT,
            source_district TEXT,
            source_crop TEXT,
            source_query_type TEXT,
            query_language TEXT,
            answer_language TEXT,
            historical INTEGER NOT NULL CHECK (historical = 1),
            verified INTEGER NOT NULL CHECK (verified = 0),
            safety_flags TEXT NOT NULL,
            licence TEXT NOT NULL,
            normalization_warnings TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_kcc_state ON kcc_pairs(state_key);
        CREATE INDEX IF NOT EXISTS idx_kcc_district ON kcc_pairs(district_key);
        CREATE INDEX IF NOT EXISTS idx_kcc_crop ON kcc_pairs(crop_key);
        CREATE INDEX IF NOT EXISTS idx_kcc_season ON kcc_pairs(season_key);
        CREATE INDEX IF NOT EXISTS idx_kcc_query_lang ON kcc_pairs(query_lang_key);
        CREATE INDEX IF NOT EXISTS idx_kcc_answer_lang ON kcc_pairs(answer_lang_key);
        CREATE INDEX IF NOT EXISTS idx_kcc_category ON kcc_pairs(category_key);
        CREATE INDEX IF NOT EXISTS idx_kcc_query_type ON kcc_pairs(query_type_key);
        CREATE INDEX IF NOT EXISTS idx_kcc_question_key ON kcc_pairs(question_key);
        """
    )
    try:
        connection.execute(
            """
            CREATE VIRTUAL TABLE IF NOT EXISTS kcc_fts USING fts5(
                record_id UNINDEXED,
                query,
                answer,
                tokenize='unicode61'
            )
            """
        )
    except sqlite3.OperationalError as exc:
        connection.close()
        raise RuntimeError(
            "This Python SQLite build does not provide the FTS5 extension."
        ) from exc

    connection.execute(
        "INSERT OR REPLACE INTO metadata (key, value) VALUES ('schema_version', ?)",
        (SCHEMA_VERSION,),
    )
    connection.commit()
    return connection


def _refresh_safety_flags(connection: sqlite3.Connection) -> int:
    current_version = connection.execute(
        "SELECT value FROM metadata WHERE key = 'safety_classifier_version'"
    ).fetchone()
    if current_version and current_version["value"] == SAFETY_CLASSIFIER_VERSION:
        return 0

    refreshed = 0
    for row in connection.execute("SELECT id, raw_json FROM kcc_pairs"):
        record = json.loads(row["raw_json"])
        flags = json.dumps(classify_safety(record))
        connection.execute(
            "UPDATE kcc_pairs SET safety_flags = ? WHERE id = ?",
            (flags, row["id"]),
        )
        refreshed += 1
    connection.execute(
        "INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
        ("safety_classifier_version", SAFETY_CLASSIFIER_VERSION),
    )
    connection.commit()
    return refreshed


def refresh_safety_flags(database_path: Path) -> int:
    """Reclassify stored raw records without changing their original text."""
    connection = initialize_database(database_path)
    try:
        return _refresh_safety_flags(connection)
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _canonical_record_hash(record: dict[str, Any]) -> str:
    canonical = json.dumps(
        record,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _key(value: str | None) -> str | None:
    return value.strip().casefold() if value else None


def _reject(
    stream: Any,
    line_number: int,
    reason: str,
    record_id: str | None = None,
) -> None:
    event = {"line": line_number, "reason": reason}
    if record_id:
        event["id"] = record_id
    stream.write(json.dumps(event, ensure_ascii=False) + "\n")


def ingest_jsonl(
    source_path: Path,
    database_path: Path,
    rejected_path: Path,
    *,
    limit: int = MAX_PILOT_RECORDS,
    batch_size: int = BATCH_SIZE,
    access_approved: bool,
    license_accepted: bool,
    dataset_revision: str | None = None,
) -> dict[str, Any]:
    if not access_approved:
        raise PermissionError("Hugging Face dataset access is not confirmed.")
    if not license_accepted:
        raise PermissionError(
            "CC BY-NC-SA 4.0 non-commercial terms have not been accepted."
        )
    if source_path.name != "train.jsonl":
        raise ValueError("Only the authorized data/train.jsonl file may be ingested.")
    if not 1 <= limit <= MAX_PILOT_RECORDS:
        raise ValueError(f"limit must be between 1 and {MAX_PILOT_RECORDS}")
    if not 1 <= batch_size <= MAX_PILOT_RECORDS:
        raise ValueError(f"batch_size must be between 1 and {MAX_PILOT_RECORDS}")
    if not source_path.is_file():
        raise FileNotFoundError(f"Training JSONL file not found: {source_path}")

    rejected_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path = Path(__file__).resolve().parent / "metadata.json"
    provenance = json.loads(metadata_path.read_text(encoding="utf-8"))
    connection = initialize_database(database_path)
    revision = dataset_revision or provenance["dataset_revision"]
    counts: dict[str, Any] = {
        "records_inspected": 0,
        "records_parsed": 0,
        "records_inserted": 0,
        "duplicate_ids_skipped": 0,
        "duplicate_questions_detected": 0,
        "records_skipped_capacity": 0,
        "records_rejected": 0,
        "conflicting_ids_rejected": 0,
        "data_batch_commits": 0,
        "safety_flagged_records": 0,
        "safety_records_reclassified": 0,
    }
    query_languages: Counter[str] = Counter()
    answer_languages: Counter[str] = Counter()
    crops: Counter[str] = Counter()
    states: Counter[str] = Counter()
    categories: Counter[str] = Counter()
    query_types: Counter[str] = Counter()
    years: Counter[str] = Counter()
    metadata_present: Counter[str] = Counter()
    normalization_warning_counts: Counter[str] = Counter()
    safety_flag_counts: Counter[str] = Counter()
    null_seasons = 0
    masked_records = 0

    insert_pair = """
        INSERT INTO kcc_pairs (
            id, query, answer, query_lang, query_lang_key, answer_lang,
            answer_lang_key,
            state, state_key, district, district_key, district_lgd,
            crop, crop_key, category, category_key, query_type, query_type_key,
            season, season_key,
            year, month, split, scrubbed, masked, dup_count, qkey,
            question_key, raw_json, record_hash, source_snapshot, dataset_revision,
            retrieved_at, source_dataset, source_record_id, source_year,
            source_state, source_district, source_crop, source_query_type,
            query_language, answer_language, historical, verified, safety_flags,
            licence, normalization_warnings
        ) VALUES (
            :id, :query, :answer, :query_lang, :query_lang_key, :answer_lang,
            :answer_lang_key,
            :state, :state_key, :district, :district_key, :district_lgd,
            :crop, :crop_key, :category, :category_key, :query_type, :query_type_key,
            :season, :season_key,
            :year, :month, :split, 1, :masked, :dup_count, :qkey,
            :question_key, :raw_json, :record_hash, :source_snapshot, :dataset_revision,
            :retrieved_at, :source_dataset, :source_record_id, :source_year,
            :source_state, :source_district, :source_crop, :source_query_type,
            :query_language, :answer_language, 1, 0, :safety_flags,
            :licence, :normalization_warnings
        )
    """

    try:
        counts["safety_records_reclassified"] = _refresh_safety_flags(connection)
        existing_count = connection.execute(
            "SELECT COUNT(*) FROM kcc_pairs"
        ).fetchone()[0]
        connection.execute(
            "INSERT OR REPLACE INTO metadata (key, value) VALUES ('ingestion_status', 'in_progress')"
        )
        connection.commit()
        with source_path.open("rb") as source, rejected_path.open(
            "a", encoding="utf-8"
        ) as rejected:
            for line_number, raw_line in enumerate(source, start=1):
                if counts["records_inspected"] >= limit:
                    break
                counts["records_inspected"] += 1
                record_id: str | None = None
                record: Any = None
                try:
                    line = raw_line.decode("utf-8").strip()
                    record = json.loads(line)
                    validated = validate_pair(record)
                    record_id = validated["id"]
                except UnicodeDecodeError:
                    counts["records_rejected"] += 1
                    _reject(rejected, line_number, "invalid_utf8")
                    continue
                except (json.JSONDecodeError, InvalidRecordError) as exc:
                    counts["records_rejected"] += 1
                    if "duplicate_id" in str(exc):
                        counts["conflicting_ids_rejected"] += 1
                    if isinstance(record, dict):
                        value = record.get("id")
                        record_id = value if isinstance(value, str) else None
                    _reject(rejected, line_number, str(exc), record_id)
                    continue
                counts["records_parsed"] += 1

                raw_json = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
                record_hash = _canonical_record_hash(record)
                existing = connection.execute(
                    "SELECT record_hash FROM kcc_pairs WHERE id = ?",
                    (record_id,),
                ).fetchone()
                if existing:
                    if existing["record_hash"] == record_hash:
                        counts["duplicate_ids_skipped"] += 1
                        continue
                    counts["records_rejected"] += 1
                    counts["conflicting_ids_rejected"] += 1
                    _reject(
                        rejected,
                        line_number,
                        "duplicate_id_conflicts_with_existing_record",
                        record_id,
                    )
                    continue

                duplicate_question = connection.execute(
                    "SELECT 1 FROM kcc_pairs WHERE question_key = ? LIMIT 1",
                    (validated["question_key"],),
                ).fetchone()
                if duplicate_question:
                    counts["duplicate_questions_detected"] += 1
                if existing_count + counts["records_inserted"] >= MAX_PILOT_RECORDS:
                    counts["records_skipped_capacity"] += 1
                    continue

                row = {
                    **validated,
                    "state_key": _key(validated["state"]),
                    "district_key": _key(validated["district"]),
                    "crop_key": _key(validated["crop"]),
                    "season_key": _key(validated["season"]),
                    "raw_json": raw_json,
                    "record_hash": record_hash,
                    "source_snapshot": provenance["source_snapshot"],
                    "dataset_revision": revision,
                    "retrieved_at": datetime.now(timezone.utc).isoformat(),
                    "source_dataset": provenance["dataset_id"],
                    "source_record_id": record_id,
                    "source_year": validated["year"],
                    "source_state": validated["state"],
                    "source_district": validated["district"],
                    "source_crop": validated["crop"],
                    "source_query_type": validated["query_type"],
                    "query_language": validated["query_lang"],
                    "answer_language": validated["answer_lang"],
                    "safety_flags": json.dumps(validated["safety_flags"]),
                    "licence": provenance["dataset_license"],
                    "normalization_warnings": json.dumps(
                        validated["normalization_warnings"]
                    ),
                }
                connection.execute(insert_pair, row)
                connection.execute(
                    "INSERT INTO kcc_fts (record_id, query, answer) VALUES (?, ?, ?)",
                    (record_id, validated["query"], validated["answer"]),
                )
                counts["records_inserted"] += 1
                for field in METADATA_FIELDS:
                    value = validated.get(field)
                    if value is not None and not (
                        isinstance(value, str) and not value.strip()
                    ):
                        metadata_present[field] += 1
                for counter, value in (
                    (query_languages, validated["query_lang_key"]),
                    (answer_languages, validated["answer_lang_key"]),
                    (crops, validated["crop"]),
                    (states, validated["state"]),
                    (categories, validated["category"]),
                    (query_types, validated["query_type"]),
                    (years, validated["year"]),
                ):
                    counter[str(value) if value is not None else "unknown"] += 1
                if validated["season"] is None:
                    null_seasons += 1
                if validated["masked"]:
                    masked_records += 1
                if validated["normalization_warnings"]:
                    normalization_warning_counts.update(
                        validated["normalization_warnings"]
                    )
                if validated["safety_flags"]:
                    counts["safety_flagged_records"] += 1
                    safety_flag_counts.update(validated["safety_flags"])
                if counts["records_inserted"] % batch_size == 0:
                    connection.commit()
                    counts["data_batch_commits"] += 1

        connection.executemany(
            "INSERT OR REPLACE INTO metadata (key, value) VALUES (?, ?)",
            (
                ("dataset_id", provenance["dataset_id"]),
                ("dataset_revision", revision),
                ("source_snapshot", provenance["source_snapshot"]),
                ("dataset_license", provenance["dataset_license"]),
                ("source_attribution", provenance["source_attribution"]),
                ("original_source_license", provenance["original_source_license"]),
                ("access_approved", "true"),
                ("license_accepted", "true"),
                ("commercial_use", "false"),
                ("ingestion_status", "complete"),
                ("pilot_record_cap", str(MAX_PILOT_RECORDS)),
                ("records_inserted", str(counts["records_inserted"])),
                ("ingestion_dataset_revision", revision),
                ("safety_classifier_version", SAFETY_CLASSIFIER_VERSION),
            ),
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    inserted = counts["records_inserted"]
    counts["records_skipped"] = (
        counts["duplicate_ids_skipped"] + counts["records_skipped_capacity"]
    )
    counts["query_language_distribution"] = dict(sorted(query_languages.items()))
    counts["answer_language_distribution"] = dict(sorted(answer_languages.items()))
    counts["crop_distribution"] = dict(sorted(crops.items()))
    counts["state_distribution"] = dict(sorted(states.items()))
    counts["category_distribution"] = dict(sorted(categories.items()))
    counts["query_type_distribution"] = dict(sorted(query_types.items()))
    counts["year_distribution"] = dict(sorted(years.items()))
    counts["null_season_records"] = null_seasons
    counts["masked_records"] = masked_records
    counts["scrubbed_records"] = inserted
    counts["metadata_completeness"] = {
        field: {
            "present": metadata_present[field],
            "missing": inserted - metadata_present[field],
            "percent": round(metadata_present[field] * 100 / inserted, 2)
            if inserted
            else 0.0,
        }
        for field in METADATA_FIELDS
    }
    counts["normalization_warning_counts"] = dict(
        sorted(normalization_warning_counts.items())
    )
    counts["safety_flag_counts"] = dict(sorted(safety_flag_counts.items()))
    LOGGER.info("KCC training ingest completed: %s", counts)
    return counts


def iter_jsonl(path: Path) -> Iterator[dict[str, Any]]:
    """Yield JSON objects one line at a time for development evaluation."""
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON") from exc
            if not isinstance(record, dict):
                raise ValueError(f"{path}:{line_number}: record must be an object")
            yield record
