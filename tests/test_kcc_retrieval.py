from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from knowledge_base.kcc.evaluate import evaluate_dev
from knowledge_base.kcc.retrieval import KCCRetriever
from knowledge_base.kcc.safety import classify_safety
from knowledge_base.kcc.storage import ingest_jsonl, refresh_safety_flags


def _test_record(
    record_id: str,
    *,
    query: str = "tomato leaves have yellow spots",
    answer: str = "This is a test-only historical answer.",
    answer_lang: str = "hi",
    query_type: str = "General Information",
    split: str = "train",
) -> dict[str, object]:
    return {
        "id": record_id,
        "query": query,
        "answer": answer,
        "query_lang": "en",
        "answer_lang": answer_lang,
        "state": "PUNJAB",
        "district": "TEST DISTRICT",
        "district_lgd": None,
        "crop": "Tomato",
        "category": "Vegetable",
        "query_type": query_type,
        "season": "KHARIF",
        "year": 2023,
        "month": 6,
        "split": split,
        "scrubbed": True,
        "masked": False,
        "dup_count": 1,
        "qkey": "test-key",
        "kind": "qa",
    }


class KCCPipelineTests(unittest.TestCase):
    def _retrieve_records(self, records: list[dict[str, object]], question: str, **filters):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "train.jsonl"
            source.write_text(
                "\n".join(json.dumps(row) for row in records) + "\n",
                encoding="utf-8",
            )
            database = root / "index.sqlite3"
            ingest_jsonl(
                source,
                database,
                root / "rejected.jsonl",
                access_approved=True,
                license_accepted=True,
            )
            return KCCRetriever(database, enabled=True).search(question, **filters)

    def test_rice_query_abstains_on_potato_and_tomato_records(self) -> None:
        for crop, record_id in (("Potato", "potato"), ("Tomato", "tomato")):
            record = _test_record(
                f"test-{record_id}",
                query=f"{crop.lower()} leaves have yellow spots",
            )
            record["crop"] = crop
            result = self._retrieve_records([record], "rice leaves have yellow spots")
            self.assertTrue(result.abstained)
            self.assertEqual(result.candidates, [])

    def test_relevant_rice_question_ranks_above_generic_match(self) -> None:
        rice = _test_record("test-rice", query="rice leaf blast symptoms")
        rice["crop"] = "Rice"
        generic = _test_record("test-generic", query="rice crop symptoms")
        generic["crop"] = "9999"
        result = self._retrieve_records(
            [generic, rice], "rice leaf blast symptoms", limit=2
        )
        self.assertFalse(result.abstained)
        self.assertEqual(
            [candidate["id"] for candidate in result.candidates],
            ["test-rice", "test-generic"],
        )

    def test_multiword_crop_alias_matches_as_a_phrase(self) -> None:
        record = _test_record(
            "test-sugarcane",
            query="sugarcane stem borer symptoms",
        )
        record["crop"] = "Sugar cane"
        result = self._retrieve_records(
            [record], "sugar cane stem borer symptoms"
        )
        self.assertFalse(result.abstained)
        self.assertEqual(result.candidates[0]["id"], "test-sugarcane")

    def test_query_with_multiple_crop_names_abstains_as_ambiguous(self) -> None:
        record = _test_record(
            "test-rice-ambiguous",
            query="rice leaf blast symptoms",
        )
        record["crop"] = "Rice"
        result = self._retrieve_records(
            [record], "rice and potato leaf blast symptoms"
        )
        self.assertTrue(result.abstained)
        self.assertEqual(result.abstention_reason, "conflicting_crop_mentions")
        self.assertEqual(result.candidates, [])

    def test_relevant_safety_flagged_rice_record_remains_withheld(self) -> None:
        record = _test_record(
            "test-rice-risky",
            query="rice pesticide treatment for leaf disease",
            answer="Use a pesticide spray.",
            query_type="Plant Protection",
        )
        record["crop"] = "Rice"
        result = self._retrieve_records(
            [record], "rice pesticide treatment for leaf disease"
        )
        self.assertTrue(result.abstained)
        self.assertEqual(result.abstention_reason, "safety_review_required")
        self.assertEqual(result.candidates[0]["answer"], None)
        self.assertTrue(result.candidates[0]["safety_review_required"])

    def test_metadata_filters_and_database_license_gate_remain_enforced(self) -> None:
        record = _test_record("test-filtered", query="tomato leaves yellow spots")
        matched = self._retrieve_records(
            [record],
            "tomato leaves yellow spots",
            answer_language="hi",
            crop="tomato",
            state="punjab",
        )
        self.assertFalse(matched.abstained)
        self.assertEqual(matched.candidates[0]["id"], "test-filtered")

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "train.jsonl"
            source.write_text(json.dumps(record) + "\n", encoding="utf-8")
            database = root / "index.sqlite3"
            ingest_jsonl(
                source,
                database,
                root / "rejected.jsonl",
                access_approved=True,
                license_accepted=True,
            )
            with closing(sqlite3.connect(database)) as connection:
                connection.execute(
                    "UPDATE metadata SET value='false' WHERE key='license_accepted'"
                )
                connection.commit()
            gated = KCCRetriever(database, enabled=True).search(
                "tomato leaves yellow spots"
            )
            self.assertTrue(gated.abstained)
            self.assertEqual(gated.abstention_reason, "license_gate_closed")

    def test_ingestion_requires_access_and_license_confirmation(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            with self.assertRaises(PermissionError):
                ingest_jsonl(
                    root / "not-present.jsonl",
                    root / "index.sqlite3",
                    root / "rejected.jsonl",
                    access_approved=False,
                    license_accepted=False,
                )
            self.assertFalse((root / "index.sqlite3").exists())

    def test_ingestion_rejects_non_training_file_names(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "test.jsonl"
            source.write_text("", encoding="utf-8")
            with self.assertRaises(ValueError):
                ingest_jsonl(
                    source,
                    root / "index.sqlite3",
                    root / "rejected.jsonl",
                    access_approved=True,
                    license_accepted=True,
                )
            self.assertFalse((root / "index.sqlite3").exists())

    def test_ingestion_is_streamed_gated_and_preserves_original_json(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "train.jsonl"
            original = _test_record("test-pair-1")
            original["hard_negative"] = "untouched test-only metadata"
            conflicting = {**original, "answer": "different test-only answer"}
            dev_row = _test_record("dev-pair-1", split="dev")
            malformed = '{"id":'
            source.write_text(
                "\n".join(
                    json.dumps(row, ensure_ascii=False)
                    for row in (original, original, conflicting, dev_row)
                )
                + "\n"
                + malformed
                + "\n",
                encoding="utf-8",
            )
            database = root / "index.sqlite3"
            rejected = root / "rejected.jsonl"

            counts = ingest_jsonl(
                source,
                database,
                rejected,
                access_approved=True,
                license_accepted=True,
            )

            self.assertEqual(counts["records_inserted"], 1)
            self.assertEqual(counts["duplicate_ids_skipped"], 1)
            self.assertEqual(counts["records_rejected"], 3)
            with closing(sqlite3.connect(database)) as connection:
                row = connection.execute(
                    "SELECT raw_json FROM kcc_pairs WHERE id = 'test-pair-1'"
                ).fetchone()
                metadata = dict(
                    connection.execute("SELECT key, value FROM metadata").fetchall()
                )
            self.assertIn("untouched test-only metadata", row[0])
            self.assertEqual(metadata["license_accepted"], "true")
            rejection_text = rejected.read_text(encoding="utf-8")
            self.assertIn("duplicate_id_conflicts_with_existing_record", rejection_text)
            self.assertNotIn("different test-only answer", rejection_text)

    def test_normalization_preserves_unicode_raw_values_and_source_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "train.jsonl"
            original = _test_record(
                "test-unicode",
                query="ধানের পাতায় দাগ",
                answer="फसल की जानकारी",
            )
            original["query_lang"] = " BN "
            original["answer_lang"] = "HI"
            original["year"] = "2021"
            original["scrubbed"] = "True"
            original["masked"] = "False"
            source.write_text(json.dumps(original, ensure_ascii=False) + "\n", encoding="utf-8")
            database = root / "index.sqlite3"

            counts = ingest_jsonl(
                source,
                database,
                root / "rejected.jsonl",
                batch_size=1,
                access_approved=True,
                license_accepted=True,
            )

            self.assertEqual(counts["records_inserted"], 1)
            self.assertEqual(counts["data_batch_commits"], 1)
            self.assertEqual(counts["query_language_distribution"], {"bn": 1})
            with closing(sqlite3.connect(database)) as connection:
                row = connection.execute(
                    """
                    SELECT query, answer, query_lang, query_lang_key, answer_lang_key,
                           year, scrubbed, masked, raw_json, historical, verified,
                           licence, source_dataset, source_record_id
                    FROM kcc_pairs WHERE id = 'test-unicode'
                    """
                ).fetchone()
            self.assertEqual(row[:8], (
                "ধানের পাতায় দাগ",
                "फसल की जानकारी",
                " BN ",
                "bn",
                "hi",
                2021,
                1,
                0,
            ))
            self.assertEqual(json.loads(row[8])["year"], "2021")
            self.assertEqual(row[9], 1)
            self.assertEqual(row[10], 0)
            self.assertEqual(row[11], "CC BY-NC-SA 4.0")
            self.assertEqual(row[12], "judicialmind/KCC-Pairs")
            self.assertEqual(row[13], "test-unicode")

    def test_malformed_optional_year_is_preserved_but_not_coerced(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "train.jsonl"
            original = _test_record("test-invalid-year")
            original["year"] = "unknown"
            source.write_text(json.dumps(original) + "\n", encoding="utf-8")
            database = root / "index.sqlite3"

            counts = ingest_jsonl(
                source,
                database,
                root / "rejected.jsonl",
                access_approved=True,
                license_accepted=True,
            )

            self.assertEqual(counts["records_inserted"], 1)
            self.assertEqual(counts["normalization_warning_counts"], {"year_not_integer": 1})
            with closing(sqlite3.connect(database)) as connection:
                year, raw_json = connection.execute(
                    "SELECT year, raw_json FROM kcc_pairs WHERE id = 'test-invalid-year'"
                ).fetchone()
            self.assertIsNone(year)
            self.assertEqual(json.loads(raw_json)["year"], "unknown")

    def test_safety_classifier_flags_brand_names_and_non_english_doses(self) -> None:
        flags = classify_safety(
            {
                "query": "ধানের পোকা",
                "answer": "Coragen 2 মিলিলিটার প্রতি লিটার স্প্রে করুন",
                "query_type": "Plant Protection",
            }
        )

        self.assertIn("agrochemical_product_name", flags)
        self.assertIn("application_quantity_or_concentration", flags)
        self.assertIn("spray_dilution_or_application_instruction", flags)

    def test_safety_flags_can_be_refreshed_from_preserved_raw_records(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "train.jsonl"
            original = _test_record(
                "test-safety-refresh",
                answer="Coragen 2 ml per litre spray.",
            )
            source.write_text(json.dumps(original) + "\n", encoding="utf-8")
            database = root / "index.sqlite3"
            ingest_jsonl(
                source,
                database,
                root / "rejected.jsonl",
                access_approved=True,
                license_accepted=True,
            )
            with closing(sqlite3.connect(database)) as connection:
                connection.execute(
                    "UPDATE metadata SET value='1' WHERE key='safety_classifier_version'"
                )
                connection.execute(
                    "UPDATE kcc_pairs SET safety_flags='[]' WHERE id='test-safety-refresh'"
                )
                connection.commit()

            self.assertEqual(refresh_safety_flags(database), 1)

            with closing(sqlite3.connect(database)) as connection:
                safety_flags, answer = connection.execute(
                    "SELECT safety_flags, answer FROM kcc_pairs WHERE id='test-safety-refresh'"
                ).fetchone()
            self.assertIn("agrochemical_product_name", json.loads(safety_flags))
            self.assertEqual(answer, "Coragen 2 ml per litre spray.")

    def test_duplicate_question_is_counted_without_collapsing_distinct_ids(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "train.jsonl"
            first = _test_record("test-question-1")
            second = _test_record("test-question-2", query="  TOMATO leaves have yellow spots  ")
            source.write_text(
                "\n".join(json.dumps(row) for row in (first, second)) + "\n",
                encoding="utf-8",
            )

            counts = ingest_jsonl(
                source,
                root / "index.sqlite3",
                root / "rejected.jsonl",
                access_approved=True,
                license_accepted=True,
            )

            self.assertEqual(counts["records_inserted"], 2)
            self.assertEqual(counts["duplicate_questions_detected"], 1)

    def test_ingestion_limit_is_hard_capped_and_reingestion_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "train.jsonl"
            rows = [_test_record(f"test-limit-{i}") for i in range(3)]
            source.write_text(
                "\n".join(json.dumps(row) for row in rows) + "\n",
                encoding="utf-8",
            )
            database = root / "index.sqlite3"

            with self.assertRaises(ValueError):
                ingest_jsonl(
                    source,
                    database,
                    root / "rejected.jsonl",
                    limit=10_001,
                    access_approved=True,
                    license_accepted=True,
                )
            first = ingest_jsonl(
                source,
                database,
                root / "rejected.jsonl",
                limit=2,
                access_approved=True,
                license_accepted=True,
            )
            second = ingest_jsonl(
                source,
                database,
                root / "rejected.jsonl",
                limit=2,
                access_approved=True,
                license_accepted=True,
            )

            self.assertEqual(first["records_inspected"], 2)
            self.assertEqual(first["records_inserted"], 2)
            self.assertEqual(second["records_inserted"], 0)
            self.assertEqual(second["duplicate_ids_skipped"], 2)
            with closing(sqlite3.connect(database)) as connection:
                self.assertEqual(
                    connection.execute("SELECT COUNT(*) FROM kcc_pairs").fetchone()[0],
                    2,
                )

    def test_retrieval_filters_abstains_and_withholds_flagged_answers(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "train.jsonl"
            safe = _test_record("test-safe")
            risky = _test_record(
                "test-risky",
                query="tomato pesticide treatment",
                answer="Use a pesticide spray.",
                query_type="Plant Protection",
            )
            source.write_text(
                "\n".join(json.dumps(row) for row in (safe, risky)) + "\n",
                encoding="utf-8",
            )
            database = root / "index.sqlite3"
            ingest_jsonl(
                source,
                database,
                root / "rejected.jsonl",
                access_approved=True,
                license_accepted=True,
            )
            retriever = KCCRetriever(database, enabled=True)

            safe_result = retriever.search(
                "tomato leaves yellow spots",
                answer_language="hi",
                crop="tomato",
                state="Punjab",
                district="test district",
                season="kharif",
                query_language="EN",
                category="vegetable",
                query_type="GENERAL INFORMATION",
            )
            unsupported_language = retriever.search(
                "tomato leaves yellow spots",
                answer_language="ta",
            )
            risky_result = retriever.search(
                "tomato pesticide treatment",
                answer_language="hi",
            )
            disabled_result = KCCRetriever(database).search(
                "tomato leaves yellow spots"
            )
            short_query_result = retriever.search("tomato")

            self.assertFalse(safe_result.abstained)
            self.assertEqual(safe_result.candidates[0]["id"], "test-safe")
            self.assertTrue(safe_result.candidates[0]["historical"])
            self.assertFalse(safe_result.candidates[0]["verified"])
            self.assertEqual(safe_result.candidates[0]["licence"], "CC BY-NC-SA 4.0")
            self.assertEqual(
                safe_result.candidates[0]["answer"],
                "This is a test-only historical answer.",
            )
            self.assertEqual(unsupported_language.abstention_reason, "no_matching_records")
            self.assertTrue(risky_result.abstained)
            self.assertEqual(risky_result.abstention_reason, "safety_review_required")
            self.assertIsNone(risky_result.candidates[0]["answer"])
            self.assertTrue(risky_result.candidates[0]["safety_review_required"])
            self.assertIn(
                "protection_topic_requires_review",
                risky_result.candidates[0]["safety_flags"],
            )
            self.assertEqual(disabled_result.abstention_reason, "license_gate_closed")
            self.assertEqual(short_query_result.abstention_reason, "query_too_short")

    def test_dev_evaluator_reports_metrics_without_using_test_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            queries = root / "dev_queries.jsonl"
            corpus = root / "dev_corpus.jsonl"
            queries.write_text(
                json.dumps(
                    {
                        "id": "test-dev-query",
                        "query": "tomato leaf yellow spots",
                        "lang": "en",
                        "answer_lang": "hi",
                        "cross_lingual": True,
                        "positives": ["test-answer-1"],
                        "split": "dev",
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            corpus.write_text(
                "\n".join(
                    json.dumps(row)
                    for row in (
                        {
                            "id": "test-answer-1",
                            "text": "tomato leaf yellow spots",
                            "crop": "Tomato",
                        },
                        {
                            "id": "test-answer-2",
                            "text": "unrelated irrigation question",
                            "crop": "Rice",
                        },
                    )
                )
                + "\n",
                encoding="utf-8",
            )

            results = evaluate_dev(queries, corpus)

            self.assertEqual(results["overall"]["Recall@5"], 1.0)
            self.assertEqual(results["overall"]["Recall@10"], 1.0)
            self.assertEqual(results["overall"]["MRR@10"], 1.0)
            self.assertEqual(results["query_lang:en"]["queries"], 1)
            self.assertEqual(results["answer_lang:hi"]["queries"], 1)
            self.assertEqual(results["cross_lingual:true"]["queries"], 1)
            with self.assertRaises(ValueError):
                evaluate_dev(root / "test_queries.jsonl", corpus)


if __name__ == "__main__":
    unittest.main()
