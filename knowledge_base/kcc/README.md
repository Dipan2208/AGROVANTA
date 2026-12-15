# KCC-Pairs research retrieval

This package is a local, non-commercial research pipeline for the gated
[JudicialMind KCC-Pairs dataset](https://huggingface.co/datasets/judicialmind/KCC-Pairs).
It never downloads the complete dataset. Its optional Hugging Face ingestion
command uses bounded HTTP Range requests against the training split only.
Commercial use requires separate permission from the dataset authors.

The dataset card describes 4,996,402 question-answer pairs and reports these
splits: 3,954,756 train, 41,736 dev, 546,237 test, and 453,673 test_seen rows.
It also lists 502,060 query-pair rows. The retrieval benchmark has 2,000 dev
queries with a 100,000-answer dev corpus, and 5,000 test queries with a
100,000-answer test corpus. These are card-reported counts. The completed
local pilot is described in
[`docs/kcc-training-pilot.md`](../../docs/kcc-training-pilot.md); it is a
10,000-record training-only diagnostic sample, not a full-dataset analysis.

The card's language tags are English, Hindi, Marathi, Gujarati, Punjabi,
Kannada, Odia, and Bengali. It does not publish per-split language counts.
Its public test-benchmark summary lists English queries paired with Hindi,
English, Marathi, Gujarati, Punjabi, Kannada, and an "other" group. These
benchmark summary counts are not full-dataset language coverage. Telugu and
Tamil are not among the card's language tags. No six-language support claim is
made.

The card documents record IDs, original queries and answers, query/answer
language codes, state and district, crop/category, query type, season, year and
month, split, scrub/mask flags, duplicate count, normalized query key, record
kind, and a training-only hard negative. The card says `district_lgd` is null
in this release. The pilot also found it null in all 10,000 sampled records;
measured field coverage is reported in the pilot document.

The card reports these 5,000 test-query language pairs: en -> hi 2,022,
en -> en 1,797, en -> mr 700, en -> gu 292, en -> pa 79, en -> kn 73,
and other 37.
These counts describe the benchmark only; the gated test files were not read or
used by this implementation.

## Dataset access and licence gate

1. Review and accept the dataset terms on Hugging Face using an authorized
   account. This project must remain non-commercial while using KCC-Pairs.
2. Authenticate locally with Hugging Face's supported credential flow. Never
   paste or store a token in chat, source code, or repository files.
3. Use the bounded training-sample command below with both explicit
   confirmations. Its staging JSONL is temporary and is removed after ingest.

The ingestion command requires `--access-approved` and
`--accept-non-commercial-license`. These flags are operator confirmations,
not a substitute for Hugging Face approval or legal review. The API also
requires `AGROVANTA_KCC_NONCOMMERCIAL_ONLY=true`; it is disabled by default.

## Controlled training-only pilot

The default and hard maximum are 10,000 records. The remote command pins the
Hugging Face revision, samples complete lines from 102 evenly spaced byte
windows in `data/train.jsonl`, and enforces a 32 MiB transfer ceiling. Every
request must return HTTP 206 with an exact `Content-Range`; a server response
that does not prove bounded access aborts before ingestion. This systematic
byte-stratified sample is diagnostic, not a statistical population estimate.
Only records marked `split=train`, `kind=qa`, and scrubbed are eligible.
SQLite commits are configurable batches (default 500); record IDs make repeats
idempotent, and the total local index is capped at 10,000 records.

```powershell
python -m knowledge_base.kcc.stream_train `
  --access-approved `
  --accept-non-commercial-license
```

For an already-staged local `train.jsonl`, the local-only command is:

```powershell
python -m knowledge_base.kcc.ingest `
  --input C:\private-data\train.jsonl `
  --max-records 10000 `
  --batch-size 500 `
  --access-approved `
  --accept-non-commercial-license
```

There is no unlimited-ingestion option. Never use `dev`, `test`, `test_seen`,
retrieval benchmark files, or `train_qq.jsonl` as ingestion sources.

Original record IDs, question/answer strings, raw JSON values, and provenance
are retained. Exact normalized question duplicates are counted but retained;
only repeated IDs with identical records are skipped, while conflicting IDs
are rejected and logged. Optional integer fields are normalized only when
valid, language filter keys are normalized without replacing their originals,
and boolean-like values are parsed explicitly. Invalid records are logged
without copying their full contents. The SQLite database and rejected log are
ignored by Git.

## Retrieval and safety

The baseline uses SQLite FTS5 `unicode61` tokenization and BM25 ranking over the
original query and answer text, followed by a simple token-overlap abstention
heuristic. It is lexical only: it does not translate, detect language, or
perform semantic retrieval. Relevance values are not calibrated probabilities.
Questions with fewer than two searchable tokens are rejected as too short.
Crop, state, district, season, category, query type, query language, and
preferred answer-language filters are exact metadata filters when values exist.

Returned answers preserve their original text and are labeled as historical
KCC responses, not current or verified agricultural recommendations. A
conservative keyword/category classifier withholds flagged pesticide,
fertilizer, plant-protection, and treatment content pending expert review.
It is incomplete and is not an agricultural correctness or safety validator.
Current verified ICAR/KVK advisories are not integrated; KCC content is not a
substitute for them.

The API is `POST /api/v1/ask`. With no authorized local index or
with the non-commercial gate closed, it returns an explicit abstention rather
than a generated answer. Farmer questions are not persisted by this endpoint.

## Development evaluation

After access is approved, evaluate only with the separate dev benchmark files:

```powershell
python -m knowledge_base.kcc.evaluate `
  --queries C:\private-data\KCC-Pairs\retrieval\dev_queries.jsonl `
  --corpus C:\private-data\KCC-Pairs\retrieval\dev_corpus.jsonl
```

The evaluator builds a temporary SQLite index from the dev corpus only and
reports Recall@5, Recall@10, and MRR@10 overall, by query language, by answer
language, and by cross-lingual status. It rejects non-dev queries and filenames
other than the dev benchmark names. The test benchmark must remain untouched
until the retrieval method and thresholds are finalized. No independent
benchmark files were read or evaluated for this pilot; only training-record
diagnostics and synthetic unit fixtures were used.

## Attribution and licence metadata

Attribution follows the dataset card: JudicialMind, *KCC-Pairs*; original data
from the Department of Agriculture and Farmers Welfare, Ministry of
Agriculture and Farmers Welfare, Kisan Call Centre. The card identifies source
resource `cef25fe2-9231-4128-8aec-2c948fedd43f` and a May 2026 source snapshot.
The original source is identified as GODL-India; the KCC-Pairs compilation and
its derived annotations/benchmark are CC BY-NC-SA 4.0. Preserve both notices.
Any redistribution or adaptation must be reviewed for the applicable
attribution and share-alike obligations. Do not use this dataset or its
derivatives commercially without separate permission.
