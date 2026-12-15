# AGROVANTA KCC-Pairs training pilot

**Status:** completed, training split only
**Retrieval date:** 2026-10-17
**Use restriction:** non-commercial research only

## Dataset and method

The source is [JudicialMind KCC-Pairs](https://huggingface.co/datasets/judicialmind/KCC-Pairs),
revision `88ab0a9d6d2bafc1e19fddbbaecd1f06286ce440`. The dataset card reports
3,954,756 training rows and a 2.74 GB training file (locally reported size:
2,743,405,958 bytes). The dataset is licensed CC BY-NC-SA 4.0; its card
attributes the original Kisan Call Centre data to the Department of Agriculture
and Farmers Welfare and identifies GODL-India as the original-source licence.
Commercial use is not permitted without separate permission. Attribution and
applicable share-alike conditions must be preserved.

The pilot used the locally authenticated Hugging Face credential without
printing or storing it. It accessed only `data/train.jsonl`. The initial schema
preview read a bounded 65,536-byte range. The pilot then requested 102
byte-stratified 256 KiB ranges from the pinned training file. Each response had
to be HTTP 206 with an exact `Content-Range`; the run stopped on any mismatch.
The pilot ranges transferred 26,738,688 bytes; including the earlier preview,
the measured total was 26,804,224 bytes. The configured transfer ceiling was
32 MiB per pilot run. The temporary JSONL staging file was removed after
ingestion. No dev, test, test_seen, or retrieval benchmark file was accessed.

The sample is systematically spread across byte offsets, rather than taken
from only the beginning of the file. It is still a diagnostic sample, not a
random sample or a statistical population estimate. It is reproducible for the
pinned revision and sampling configuration.

## Ingestion results

| Measure | Observed |
|---|---:|
| Maximum permitted | 10,000 |
| Records staged and inspected | 10,000 |
| Valid JSON records parsed | 10,000 |
| Records inserted | 10,000 |
| Duplicate record IDs skipped | 0 |
| Normalized duplicate questions detected (retained) | 1,229 |
| Invalid/rejected records | 0 |
| Capacity skips | 0 |
| Safety-review-flagged records after classifier refresh | 7,273 |
| SQLite data-batch commits | 20 |
| Invalid optional-field normalization warnings | 0 |
| Disk used (SQLite index plus rejected log) | 24,961,024 bytes (about 23.80 MiB) |

Duplicate questions are detected by Unicode NFKC normalization, case-folding,
and whitespace normalization. Distinct source IDs are retained even when the
normalized question is duplicated. The SQLite rows preserve the original
question, answer, and complete JSON object, along with source ID, year, region,
crop, query type, original language tags, revision, licence, historical and
verification flags, and safety flags.

All inserted rows were marked `historical=true` and `verified=false`. All
10,000 had `scrubbed=true`; 735 had `masked=true`.

## Measured coverage and data quality

### Language tags

| Query language tag | Records |
|---|---:|
| `en` | 9,986 |
| `hinglish` | 12 |
| `und` | 2 |

| Answer language tag | Records |
|---|---:|
| `en` | 7,535 |
| `hi` | 1,232 |
| `mr` | 527 |
| `gu` | 430 |
| `pa` | 91 |
| `kn` | 12 |
| `or` | 3 |
| `te` | 1 |
| missing/unknown | 169 |

The dataset card lists `en`, `hi`, `mr`, `gu`, `pa`, `kn`, `or`, and `bn`;
`te` and `ta` are not listed. This sample contained one `te` answer tag, but
no `bn` or `ta` answer tags. It contained no query-language records tagged
`bn`, `hi`, `te`, `ta`, or `pa`. Thus this pilot does **not** establish
six-language query understanding or support.

### Metadata and geography

| Field | Present | Missing |
|---|---:|---:|
| Query language | 10,000 (100%) | 0 |
| Answer language | 9,831 (98.31%) | 169 |
| State and district labels | 10,000 each (100%) | 0 |
| District LGD code | 0 (0%) | 10,000 |
| Crop, category, query type | 10,000 each (100%) | 0 |
| Season | 3,250 (32.5%) | 6,750 |
| Year, month, duplicate count, qkey | 10,000 each (100%) | 0 |
| `hard_negative` | 9,903 (99.03%) | 97 |

The sample contains 8 distinct normalized state labels and 243 distinct
normalized district labels: Bihar, Gujarat, Haryana, Karnataka, Maharashtra,
Odisha, Punjab, and Rajasthan. District LGD identifiers were absent, so these
are source district-name strings, not verified district-code coverage.

There are 276 distinct crop field values, 24 category values, and 100 query
type values. Some crop/category/query-type values are numeric-looking codes
(including `0` and `9999`); no codebook was applied, and those original values
remain intact. The year range is 2009â€“2023 (15 distinct years). Coverage counts
are for this sample only.

## Retrieval diagnostics

No independent benchmark was used, and no Recall@5, Recall@10, or MRR score is
claimed. The following are training-subset diagnostics, not accuracy estimates:

- An exact original-question query retrieved its source record.
- A lexical near-query made by dropping a token also retrieved the record.
- Exact crop, state, district, season, category, query-language, and
  answer-language filters were exercised; a deliberately mismatched crop
  returned `no_matching_records`.
- Exact English-question retrieval with an answer-language filter returned
  unflagged records for Hindi, Gujarati, Marathi, and Punjabi in the diagnostic
  sample. This tests matching known pairs; it does not test translated or
  semantically cross-lingual queries.
- The sample had 1,225 `en`â†’`hi`, 430 `en`â†’`gu`, 527 `en`â†’`mr`, and 91
  `en`â†’`pa` question/answer-tag pairs. Bengali and Tamil had no pairs; Telugu
  had one `en`â†’`te` pair and no unflagged records.
- After filtering for unflagged records, representative exact retrieval
  diagnostics displayed historical answer candidates for English questions
  paired with Hindi, Gujarati, Marathi, and Punjabi. The sample contained 521,
  99, 126, and 31 unflagged records for those answer tags, respectively; this
  does not assert that every record was individually evaluated.
- A deliberately low-overlap query abstained with `low_lexical_overlap`.
- A flagged historical answer was withheld; the candidate retained its source
  metadata and safety flags.
- Missing district LGD values did not break retrieval.

## Safety limitations

After refreshing the stored flags with classifier version 2, the classifier
flagged 7,273 records for review. Its overlapping flag counts were: protection
topic 5,077; quantities/concentrations 6,288; treatment or application
language 3,216; fertilizer instructions 1,336; spray/dilution instructions
1,495; generic chemical/product terms 988; and selected agrochemical product
names 356. These are keyword/category flags, not findings that records are
hazardous or correct. The product-name list is illustrative, and the
multilingual patterns are incomplete; names and safety-sensitive wording can
be missed, and ordinary text can be over-flagged.

Flagged answers are withheld by retrieval. Unflagged answers remain historical,
unverified KCC text and must not be presented as current advice. No current
ICAR, KVK, agricultural-university, or government recommendation source was
added or represented as verified. The backend remains opt-in through
`AGROVANTA_KCC_NONCOMMERCIAL_ONLY=true`.

## Implementation and validation

Existing SQLite/FTS5 storage, BM25 lexical retrieval, `/api/v1/ask`, and the
Farmer Assistant were extended rather than replaced. The ingestion path now
has a hard 10,000-record ceiling, configurable batches, interrupted-run
idempotence by source ID, normalized metadata keys without overwriting raw
values, duplicate-question counts, rejection logging, and bounded authenticated
Range streaming.

Files created or modified:

- `docs/kcc-training-pilot.md` â€” measured pilot results and limitations.
- `knowledge_base/kcc/stream_train.py` â€” authenticated bounded range sampler.
- `knowledge_base/kcc/safety.py` â€” multilingual, versioned, incomplete safety
  flagger and selected product-name rules.
- `knowledge_base/kcc/storage.py`, `ingest.py`, `retrieval.py` â€” ingestion,
  provenance, filtering, and answer-withholding changes.
- `knowledge_base/kcc/metadata.json`, `knowledge_base/kcc/README.md` â€” current
  access/licence state and pipeline documentation.
- `backend/main.py` â€” retrieval filters and provenance/safety response fields.
- `frontend/src/pages/AskAgrovanta.jsx` â€” pilot and uneven-coverage wording.
- `requirements.txt` â€” Hugging Face Hub client for cached authentication.
- `tests/test_kcc_retrieval.py`, `tests/test_kcc_stream.py`,
  `tests/test_kcc_backend.py` â€” focused ingestion, retrieval, stream, and API
  tests.

Validation:

- `.\.venv\Scripts\python.exe -m unittest discover -s tests` â€” 42 tests passed,
  including 18 KCC-specific tests. The evaluator unit test uses synthetic
  temporary fixtures; no benchmark files were read.
- `Set-Location frontend; npm.cmd run build` â€” passed. Vite emitted the
  existing `FieldOrbitScene` chunk-size warning (>500 kB).
- Training-only retrieval diagnostics passed for exact and lexical near-query
  retrieval, metadata filters, low-confidence abstention, and safety
  withholding. These are not independent benchmark metrics.

## Remaining work

Before any expansion, review the numeric metadata codes and duplicate-question
policy, independently assess licensing and redistribution obligations, and
obtain current trusted advisory sources for safety-critical topics. Evaluate
multilingual and cross-lingual behavior with a permitted, separate evaluation
set. Telugu/Tamil query coverage, Bengali coverage, non-English query retrieval,
semantic retrieval, current agronomic verification, and commercial use remain
unsupported or unverified.
