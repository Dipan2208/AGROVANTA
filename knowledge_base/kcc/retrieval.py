from __future__ import annotations

import math
import re
import sqlite3
import json
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Any


SOURCE = {
    "organisation": "JudicialMind; original source: Department of Agriculture and Farmers Welfare, Kisan Call Centre",
    "dataset_title": "KCC-Pairs: Kisan Call Centre question-answer pairs",
    "dataset_url": "https://huggingface.co/datasets/judicialmind/KCC-Pairs",
    "source_url": "https://api.data.gov.in/resource/cef25fe2-9231-4128-8aec-2c948fedd43f",
    "attribution": "JudicialMind, KCC-Pairs; original data: Department of Agriculture and Farmers Welfare, Ministry of Agriculture and Farmers Welfare, Kisan Call Centre farmer queries.",
    "dataset_revision": "88ab0a9d6d2bafc1e19fddbbaecd1f06286ce440",
    "source_snapshot": "May 2026",
    "dataset_license": "CC BY-NC-SA 4.0 (non-commercial use only)",
    "original_source_license": "Government Open Data License - India (GODL-India)",
}
TOKEN_PATTERN = re.compile(r"[\w]+", flags=re.UNICODE)
MIN_OVERLAP_RATIO = 0.30
MAX_QUERY_TOKENS = 48
MAX_CANDIDATES = 50

# Conservative English crop aliases used only for lexical crop checks.
CROP_ALIASES = {
    "rice": {"rice", "paddy", "dhan"},
    "wheat": {"wheat"},
    "maize": {"maize", "corn"},
    "potato": {"potato", "potatoes"},
    "tomato": {"tomato", "tomatoes"},
    "onion": {"onion", "onions"},
    "cotton": {"cotton"},
    "sugarcane": {"sugarcane", "sugar cane"},
    "soybean": {"soybean", "soyabean", "soya"},
    "groundnut": {"groundnut", "peanut", "peanuts"},
    "mustard": {"mustard"},
    "chickpea": {"chickpea", "chickpeas", "gram", "chana"},
    "banana": {"banana", "bananas"},
    "mango": {"mango", "mangoes"},
}
_ALIAS_TO_CROP = {
    alias: crop for crop, aliases in CROP_ALIASES.items() for alias in aliases
}
_CROP_ALIAS_TOKENS = {
    token for aliases in CROP_ALIASES.values()
    for alias in aliases for token in alias.split()
}
_GENERIC_TOPIC_WORDS = {
    "a", "about", "advice", "and", "are", "be", "can", "crop", "crops",
    "do", "does", "for", "give", "how", "i", "in", "is", "it", "my",
    "of", "on", "please", "the", "to", "what", "when", "which", "why",
    "with",
}


@dataclass(frozen=True)
class RetrievalResult:
    abstained: bool
    abstention_reason: str | None
    candidates: list[dict[str, Any]]


def lexical_tokens(text: str) -> list[str]:
    return [token.casefold() for token in TOKEN_PATTERN.findall(text)]


def _crops_from_tokens(tokens: list[str]) -> set[str]:
    found: set[str] = set()
    for alias, crop in _ALIAS_TO_CROP.items():
        phrase = alias.split()
        width = len(phrase)
        if any(
            tokens[index:index + width] == phrase
            for index in range(len(tokens) - width + 1)
        ):
            found.add(crop)
    return found


def _crop_from_tokens(tokens: list[str]) -> str | None:
    crops = _crops_from_tokens(tokens)
    return next(iter(crops)) if len(crops) == 1 else None


def _crop_from_value(value: str | None) -> str | None:
    if not value:
        return None
    return _crop_from_tokens(lexical_tokens(value))


def _topic_tokens(tokens: list[str]) -> set[str]:
    return {
        token for token in tokens
        if not token.isdigit()
        and token not in _GENERIC_TOPIC_WORDS
        and token not in _CROP_ALIAS_TOKENS
    }


def _fts_query(tokens: list[str]) -> str:
    return " OR ".join(f'"{token}"' for token in tokens)


def _answer_candidate(record: sqlite3.Row) -> dict[str, Any]:
    safety_flags = json.loads(record["safety_flags"])
    safety_review_required = bool(safety_flags)
    source = {
        **SOURCE,
        "dataset_revision": record["dataset_revision"],
        "source_snapshot": record["source_snapshot"],
        "dataset_license": record["licence"],
    }
    return {
        "id": record["id"],
        "query": record["query"],
        "answer": None if safety_review_required else record["answer"],
        "query_lang": record["query_lang"],
        "answer_lang": record["answer_lang"],
        "state": record["state"],
        "district": record["district"],
        "crop": record["crop"],
        "category": record["category"],
        "query_type": record["query_type"],
        "season": record["season"],
        "year": record["year"],
        "month": record["month"],
        "dup_count": record["dup_count"],
        "retrieved_at": record["retrieved_at"],
        "source_dataset": record["source_dataset"],
        "source_record_id": record["source_record_id"],
        "source_year": record["source_year"],
        "source_state": record["source_state"],
        "source_district": record["source_district"],
        "source_crop": record["source_crop"],
        "source_query_type": record["source_query_type"],
        "query_language": record["query_language"],
        "answer_language": record["answer_language"],
        "historical": bool(record["historical"]),
        "verified": bool(record["verified"]),
        "safety_flags": safety_flags,
        "licence": record["licence"],
        "historical_unverified": True,
        "safety_review_required": safety_review_required,
        "source": source,
    }


class KCCRetriever:
    """SQLite FTS5 lexical retrieval over an explicitly enabled local index."""

    def __init__(self, database_path: Path, *, enabled: bool = False) -> None:
        self.database_path = database_path
        self.enabled = enabled

    def search(
        self,
        question: str,
        *,
        answer_language: str | None = None,
        query_language: str | None = None,
        crop: str | None = None,
        state: str | None = None,
        district: str | None = None,
        season: str | None = None,
        category: str | None = None,
        query_type: str | None = None,
        limit: int = 3,
    ) -> RetrievalResult:
        if not self.enabled:
            return RetrievalResult(True, "license_gate_closed", [])
        if not self.database_path.is_file():
            return RetrievalResult(True, "knowledge_base_not_loaded", [])

        tokens = lexical_tokens(question)[:MAX_QUERY_TOKENS]
        if not tokens:
            return RetrievalResult(True, "query_has_no_searchable_terms", [])
        if len(tokens) < 2:
            return RetrievalResult(True, "query_too_short", [])

        uri = self.database_path.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as connection:
            connection.row_factory = sqlite3.Row
            metadata = dict(
                connection.execute("SELECT key, value FROM metadata").fetchall()
            )
            if (
                metadata.get("access_approved") != "true"
                or metadata.get("license_accepted") != "true"
                or metadata.get("commercial_use") != "false"
            ):
                return RetrievalResult(True, "license_gate_closed", [])

            query_crops = _crops_from_tokens(tokens)
            if len(query_crops) > 1:
                return RetrievalResult(True, "conflicting_crop_mentions", [])

            where = ["kcc_fts MATCH ?"]
            parameters: list[Any] = [_fts_query(tokens)]
            for column, value in (
                ("query_lang_key", query_language),
                ("answer_lang_key", answer_language),
                ("crop_key", crop),
                ("state_key", state),
                ("district_key", district),
                ("season_key", season),
                ("category_key", category),
                ("query_type_key", query_type),
            ):
                if value:
                    where.append(f"p.{column} = ?")
                    parameters.append(value.strip().casefold())

            sql = f"""
                SELECT p.*,
                       bm25(kcc_fts, 2.0, 1.0) AS lexical_rank
                FROM kcc_fts
                JOIN kcc_pairs AS p ON p.id = kcc_fts.record_id
                WHERE {' AND '.join(where)}
                ORDER BY lexical_rank ASC
                LIMIT ?
            """
            parameters.extend((MAX_CANDIDATES,))
            rows = connection.execute(sql, parameters).fetchall()

        if not rows:
            return RetrievalResult(True, "no_matching_records", [])

        query_token_set = set(tokens)
        query_crop = next(iter(query_crops), None)
        query_topics = _topic_tokens(tokens)
        if not query_topics:
            return RetrievalResult(True, "low_crop_or_topic_relevance", [])
        required_matches = min(len(query_token_set), max(2, math.ceil(len(query_token_set) * 0.30)))
        ranked: list[tuple[tuple[float, ...], dict[str, Any]]] = []
        for row in rows:
            farmer_query_token_list = lexical_tokens(row["query"])
            farmer_query_tokens = set(farmer_query_token_list)
            overlap = len(query_token_set & farmer_query_tokens)
            if overlap < required_matches or overlap / len(query_token_set) < MIN_OVERLAP_RATIO:
                continue
            record_crop = _crop_from_value(row["crop"])
            record_query_crops = _crops_from_tokens(farmer_query_token_list)
            if len(record_query_crops) > 1:
                continue
            query_text_crop = next(iter(record_query_crops), None)
            if query_crop and record_crop and query_crop != record_crop:
                continue
            if query_crop and record_crop is None and query_text_crop != query_crop:
                continue

            record_topics = _topic_tokens(list(farmer_query_tokens))
            topic_overlap = len(query_topics & record_topics)
            if query_topics and topic_overlap == 0:
                continue

            crop_match = int(bool(query_crop and (record_crop == query_crop or query_text_crop == query_crop)))
            topic_coverage = topic_overlap / len(query_topics) if query_topics else 0.0
            lexical_coverage = overlap / len(query_token_set)
            # Crop agreement and actual question-topic overlap outrank generic hits.
            rank = (float(crop_match), topic_coverage, float(topic_overlap), lexical_coverage, -float(row["lexical_rank"]))
            ranked.append((rank, _answer_candidate(row)))

        ranked.sort(key=lambda item: item[0], reverse=True)
        candidates = [candidate for _, candidate in ranked[:max(1, min(limit, 10))]]

        if not candidates:
            reason = "low_crop_or_topic_relevance" if query_crop or query_topics else "low_lexical_overlap"
            return RetrievalResult(True, reason, [])
        if all(candidate["safety_review_required"] for candidate in candidates):
            return RetrievalResult(True, "safety_review_required", candidates)
        return RetrievalResult(False, None, candidates)
