from __future__ import annotations

import argparse
import json
import sqlite3
import tempfile
from collections import defaultdict
from contextlib import closing
from pathlib import Path
from typing import Any

from knowledge_base.kcc.retrieval import _fts_query, lexical_tokens
from knowledge_base.kcc.storage import iter_jsonl


def _ranked_ids(
    connection: sqlite3.Connection,
    question: str,
    *,
    limit: int = 10,
) -> list[str]:
    tokens = lexical_tokens(question)[:48]
    if not tokens:
        return []
    rows = connection.execute(
        """
        SELECT corpus.id
        FROM corpus_fts
        JOIN corpus ON corpus.id = corpus_fts.record_id
        WHERE corpus_fts MATCH ?
        ORDER BY bm25(corpus_fts) ASC
        LIMIT ?
        """,
        (_fts_query(tokens), limit),
    ).fetchall()
    return [row[0] for row in rows]


def _metric_totals() -> dict[str, float]:
    return {"queries": 0, "recall_5": 0.0, "recall_10": 0.0, "mrr_10": 0.0}


def _add_query_metrics(
    totals: dict[str, float],
    ranked: list[str],
    positives: set[str],
) -> None:
    if not positives:
        return
    totals["queries"] += 1
    totals["recall_5"] += len(set(ranked[:5]) & positives) / len(positives)
    totals["recall_10"] += len(set(ranked[:10]) & positives) / len(positives)
    for rank, record_id in enumerate(ranked[:10], start=1):
        if record_id in positives:
            totals["mrr_10"] += 1 / rank
            break


def _mean_metrics(totals: dict[str, float]) -> dict[str, float | int]:
    count = int(totals["queries"])
    if count == 0:
        return {"queries": 0, "Recall@5": 0.0, "Recall@10": 0.0, "MRR@10": 0.0}
    return {
        "queries": count,
        "Recall@5": round(totals["recall_5"] / count, 6),
        "Recall@10": round(totals["recall_10"] / count, 6),
        "MRR@10": round(totals["mrr_10"] / count, 6),
    }


def evaluate_dev(queries_path: Path, corpus_path: Path) -> dict[str, Any]:
    if queries_path.name != "dev_queries.jsonl":
        raise ValueError("Only retrieval/dev_queries.jsonl may be evaluated.")
    if corpus_path.name != "dev_corpus.jsonl":
        raise ValueError("Only retrieval/dev_corpus.jsonl may be indexed for evaluation.")

    with tempfile.TemporaryDirectory(prefix="agrovanta-kcc-dev-") as temp_dir:
        database_path = Path(temp_dir) / "dev-index.sqlite3"
        with closing(sqlite3.connect(database_path)) as connection:
            connection.execute(
                "CREATE TABLE corpus (id TEXT PRIMARY KEY, text TEXT NOT NULL)"
            )
            connection.execute(
                """
                CREATE VIRTUAL TABLE corpus_fts USING fts5(
                    record_id UNINDEXED, text, tokenize='unicode61'
                )
                """
            )
            for record in iter_jsonl(corpus_path):
                if record.get("split") not in (None, "dev"):
                    raise ValueError("The retrieval corpus contains a non-dev record.")
                record_id, text = record.get("id"), record.get("text")
                if not isinstance(record_id, str) or not record_id:
                    raise ValueError("A dev corpus record has no valid id.")
                if not isinstance(text, str) or not text:
                    raise ValueError(f"Dev corpus record {record_id} has no text.")
                connection.execute(
                    "INSERT INTO corpus (id, text) VALUES (?, ?)",
                    (record_id, text),
                )
                connection.execute(
                    "INSERT INTO corpus_fts (record_id, text) VALUES (?, ?)",
                    (record_id, text),
                )
            connection.commit()

            totals: dict[str, dict[str, float]] = defaultdict(_metric_totals)
            for query in iter_jsonl(queries_path):
                if query.get("split") != "dev":
                    raise ValueError("Only queries marked split=dev may be evaluated.")
                text = query.get("query")
                positives = query.get("positives")
                if not isinstance(text, str) or not text.strip():
                    raise ValueError("A dev query has no valid query text.")
                if not isinstance(positives, list) or not all(
                    isinstance(item, str) for item in positives
                ):
                    raise ValueError("A dev query has invalid positive answer ids.")
                if not isinstance(query.get("cross_lingual"), bool):
                    raise ValueError("A dev query has invalid cross_lingual metadata.")

                ranked = _ranked_ids(connection, text)
                positive_ids = set(positives)
                _add_query_metrics(totals["overall"], ranked, positive_ids)
                query_lang = query.get("lang") or "unknown"
                answer_lang = query.get("answer_lang") or "unknown"
                _add_query_metrics(
                    totals[f"query_lang:{query_lang}"], ranked, positive_ids
                )
                _add_query_metrics(
                    totals[f"answer_lang:{answer_lang}"], ranked, positive_ids
                )
                cross_lingual = bool(query.get("cross_lingual"))
                _add_query_metrics(
                    totals[f"cross_lingual:{str(cross_lingual).lower()}"],
                    ranked,
                    positive_ids,
                )

        return {group: _mean_metrics(values) for group, values in sorted(totals.items())}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate the lexical baseline on the dev benchmark only."
    )
    parser.add_argument("--queries", type=Path, required=True)
    parser.add_argument("--corpus", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(evaluate_dev(args.queries, args.corpus), indent=2))


if __name__ == "__main__":
    main()
