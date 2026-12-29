<h1 align="center">AGROVANTA</h1>
<h3 align="center">Farmer Advisory Chatbot Using Multilingual NLP</h3>

<p align="center">
  <strong>An AI-powered agricultural assistance system integrating multilingual natural language processing, plant disease image classification, and knowledge-based agricultural advisory.</strong>
</p>

AGROVANTA is a research-oriented farmer advisory application that combines:

- a React and Vite web interface,
- a FastAPI backend,
- an experimental 38-class MobileNetV2 plant-image classifier,
- Gemini-based multilingual text and image assistance,
- and a bounded, local KCC-Pairs knowledge retrieval pilot.

The repository is an implemented prototype, not a certified agricultural diagnosis or advisory service. Image outputs are candidate scores, not confirmed diagnoses. KCC results are historical records, not verified current recommendations.

## 1. Problem Statement

Farmers may need to interpret crop symptoms and obtain agricultural information in a language they understand. Existing sources are often fragmented, difficult to compare, or inaccessible to users who do not communicate in English.

AGROVANTA investigates an integrated workflow for:

- submitting an agricultural question,
- selecting one of six interface languages,
- uploading a plant photograph for candidate disease-class screening,
- requesting Gemini-assisted text or image responses,
- retrieving a small local sample of historical Kisan Call Centre (KCC) records,
- and communicating uncertainty and safety boundaries.

The text chat and image classifier are implemented as separate paths. The current code does not establish a validated multimodal diagnosis pipeline.

## 2. Objectives

1. Provide a multilingual farmer-facing web interface.
2. Detect supported Indic scripts and Romanized-language hints.
3. Maintain conversational context and classify general agricultural intent.
4. Use a fine-tuned MobileNetV2 model for experimental candidate plant-disease labels.
5. Retrieve historical KCC records using a local SQLite FTS5 index.
6. Protect users from unsupported dosage, mixing, and pesticide instructions.
7. Preserve dataset, model, provenance, and uncertainty limitations in the public interface.

## 3. Verified Key Features

- React SPA with Home, Plant Health, Ask AGROVANTA, Crop Advisory, Knowledge Centre, and About pages.
- Persistent language preference in browser local storage.
- English, Bengali, Hindi, Telugu, Tamil, and Punjabi UI/API language codes.
- Script-level and Romanized-language hint detection.
- Streaming Gemini chat through Server-Sent Events.
- Text translation through Gemini.
- Crop Doctor image-and-text assistance through Gemini.
- Independent `/api/v1/predict` 38-class image classifier.
- Candidate scores, quality warnings, entropy, OOD suspicion, and explicit abstention.
- Local SQLite FTS5/BM25 KCC retrieval with exact metadata filters.
- KCC candidate withholding for conservative safety flags.
- API health, chat status, and saved held-out evaluation-statistics endpoints.

## 4. Supported Languages

The implementation defines and accepts these language codes:

| Code | Language |
|---|---|
| `en` | English |
| `bn` | Bengali |
| `hi` | Hindi |
| `te` | Telugu |
| `ta` | Tamil |
| `pa` | Punjabi |

The frontend stores the selected code and sends it to chat, translation, and Crop Doctor endpoints.

### Language Implementation

The actual detector is a lightweight Unicode-script and lexical implementation:

- counts Devanagari, Bengali, Gurmukhi, Tamil, and Telugu script characters,
- treats remaining Latin text as English unless at least two Romanized hints match,
- recognizes limited Romanized hint lists for Hindi, Bengali, Telugu, Tamil, and Punjabi,
- marks text as code-switched when mixed Indic script and Latin text are detected,
- and does not use a dedicated language-detection library or language model.

This is not proven six-language query understanding. Repository routing artifacts show mixed and incomplete performance outside English, and they must not be treated as statistically representative multilingual evaluation.

## 5. System Architecture

```mermaid
flowchart LR
    U[Farmer] --> F[React + Vite frontend]
    F -->|JSON / SSE| B[FastAPI backend]
    F -->|multipart image| B

    B --> NLP[Language detection and intent heuristics]
    NLP --> C[Gemini text client]
    C --> G[Google Gemini API]

    B --> I[MobileNetV2 inference]
    I --> M[38-class candidate scores]

    B --> R[SQLite FTS5 KCC retriever]
    R --> K[10,000-record local pilot]

    G --> A[AI text or image response]
    M --> P[Uncalibrated candidate response]
    K --> H[Historical unverified candidates]
    A --> F
    P --> F
    H --> F
```

## 6. Technology Stack

| Area | Technology |
|---|---|
| Frontend | React, Vite, React Router |
| UI | CSS, Lucide, Framer Motion, Leaflet |
| Backend | Python, FastAPI, Pydantic |
| Server | Uvicorn |
| NLP | Unicode-script detection and lexical/regex heuristics |
| AI provider | Google GenAI SDK for Gemini |
| Image model | TensorFlow/Keras MobileNetV2 |
| Image processing | Pillow, TensorFlow image operations, OpenCV/Pandas-related tooling |
| Retrieval | SQLite FTS5 with BM25 |
| Tests | pytest |
| License | MIT |

The verified environment is Python 3.14.2, TensorFlow 2.22.0, NumPy 2.3.5, Node.js 24.15.0, npm 12.0.2, and pytest 9.2.0.

## 7. Repository Structure

```text
AGROVANTA/
├── backend/
│   ├── main.py
│   └── ai/
│       ├── agent.py
│       ├── client.py
│       ├── prompts.py
│       ├── safety.py
│       └── schemas.py
├── docs/
│   ├── AGROVANTA_Project_Memo.docx
│   ├── backend-production-hardening.md
│   └── kcc-training-pilot.md
├── experiments/
│   ├── evaluation/
│   ├── evaluation_finetuned/
│   └── gradcam/
├── frontend/
│   ├── public/
│   ├── src/
│   ├── .env.example
│   ├── package.json
│   └── vite.config.js
├── knowledge_base/
│   └── kcc/
├── ml/
│   ├── image_classifier/
│   └── multilingual_nlp/
├── models/
├── research/
│   └── experiments/
├── research_evaluation/
├── research_paper/
├── tests/
├── LICENSE
├── requirements.txt
└── README.md
```

The clean workspace does not contain a tracked `datasets/` or `notebooks/` directory. Do not assume those locations are available as source data.

## 8. Installation and Setup

Run all commands from a Windows CMD shell.

### 8.1 Clone

```bat
git clone https://github.com/Dipan2208/AGROVANTA.git
cd AGROVANTA
```

### 8.2 Create and Activate a Virtual Environment

```bat
py -3.14 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
```

### 8.3 Install Python Dependencies

```bat
python -m pip install -r requirements.txt
```

The root requirements pin TensorFlow 2.22.0 and NumPy 2.3.5.

### 8.4 Configure Environment Variables

Create a root `.env` file. Do not commit it.

Required for Gemini-backed chat, translation, and Crop Doctor:

```text
GEMINI_API_KEY=...
GEMINI_MODEL=...
GEMINI_FALLBACK_MODELS=...
```

- `GEMINI_API_KEY` is the provider credential.
- `GEMINI_MODEL` is the primary Gemini model name.
- `GEMINI_FALLBACK_MODELS` is an optional comma-separated fallback list.
- There is no hardcoded timeout, temperature, or fallback model in the repository's documentation; the client defaults are 45 seconds, temperature 0.45, and 1,800 max output tokens for general client calls. Chat explicitly requests 2,048 tokens, and Crop Doctor requests 2,200.

Optional KCC configuration:

```text
AGROVANTA_KCC_NONCOMMERCIAL_ONLY=true
AGROVANTA_KCC_DATABASE=C:\absolute\path\to\kcc.sqlite3
```

- KCC retrieval is disabled unless `AGROVANTA_KCC_NONCOMMERCIAL_ONLY=true`.
- `AGROVANTA_KCC_DATABASE` overrides the default `knowledge_base/kcc/data/kcc.sqlite3` path.
- The repository does not include the generated KCC SQLite database.

Frontend configuration:

```bat
cd frontend
copy .env.example .env
```

Only `VITE_API_BASE_URL` is required or used for the API client:

```text
VITE_API_BASE_URL=http://127.0.0.1:8001
```

### 8.5 Install Frontend Dependencies

```bat
cd frontend
npm ci
```

### 8.6 Start the Backend

From the repository root, with the virtual environment activated:

```bat
uvicorn backend.main:app --host 127.0.0.1 --port 8001 --reload
```

`backend/main.py` owns the FastAPI `app`; `uvicorn backend.main:app` is the correct import path. The application itself does not configure a host or port. Port 8001 is the frontend-compatible default because it matches `frontend/.env.example` and `frontend/src/services/api.js`.

Without the explicit `--port 8001`, plain Uvicorn defaults to port 8000, while the frontend will still default to port 8001.

### 8.7 Start the Frontend

In a second CMD window:

```bat
cd C:\25BCE7324\AGROVANTA
cd frontend
npm run dev
```

Vite uses its default development port, normally `http://localhost:5173`. Vite was not configured with a proxy, so browser requests use `VITE_API_BASE_URL` or the hardcoded fallback `http://127.0.0.1:8001`.

### 8.8 Access the Interface

- Frontend: `http://localhost:5173`
- Swagger UI: `http://127.0.0.1:8001/docs`
- ReDoc: `http://127.0.0.1:8001/redoc`
- OpenAPI JSON: `http://127.0.0.1:8001/openapi.json`

## 9. API Overview

No API routes require authentication. The backend enforces CORS only for local origins on ports 3000 and 5173. All requests use HTTP GET or POST. `Content-Type` is the only allowed CORS request-header configuration.

| Method | Full path | Purpose | Request | Response | Important errors |
|---|---|---|---|---|---|
| GET | `/` | Application welcome | None | `{name, version, message, docs_url}` | 500 unexpected |
| GET | `/health` | Process and model readiness | None | `{api_status, model_ready, available_classes}` | 503 model unavailable |
| POST | `/api/v1/predict` | Plant image candidate prediction | Multipart `image` JPEG/PNG/BMP, max 10 MiB | Predicted class is always abstained/null; top 3 labels/scores, quality warnings, OOD/entropy metadata | 400 empty/corrupt; 413 oversized; 415 unsupported; 500 model failure; 503 runtime/model unavailable |
| GET | `/api/v1/inference/stats` | Saved fine-tuned held-out metrics | None | `{model_name, dataset, split, metrics, limitations}` | 503 unavailable statistics |
| POST | `/api/v1/ask` | Lexical historical KCC candidates | JSON `AskRequest` | `{abstained, abstention_reason, candidates, retrieval_method, notice}` | 503 retriever unavailable |
| GET | `/api/v1/chat/status` | Gemini chat configuration status | None | `{assistant_configured}` | 500 unexpected |
| POST | `/api/v1/crop-doctor/analyze` | Gemini image/text Crop Doctor response | Multipart `image` optional; form fields `question`, `answer_language`, `candidate_labels`, `field_context` | `{answer, answer_language, historical, verified, diagnosis_confirmed, machine_generated}` | 413 oversized; 415 unsupported; 503 service unavailable |
| POST | `/api/v1/translate` | Machine-translate a draft | JSON `{text, source_language?, target_language}` | `{translated_text, target_language, machine_translated}` | 503 translation unavailable |
| POST | `/api/v1/chat` | Non-streaming Gemini-assisted chat | JSON `AskRequest` | `FarmerAIResponse` | 503 service unavailable; 500 chat failure |
| POST | `/api/v1/chat/stream` | Streaming Gemini-assisted chat | JSON `AskRequest` | `text/event-stream` events: `token`, `complete`, or `error` | 503 service unavailable |

`AskRequest` fields are `question`, optional `original_question`, `answer_language`/`language`, `query_language`, `crop`, `state`, `district`, `season`, `category`, `query_type`, and `conversation_history` (maximum 12 messages). `question` is 1–800 characters and cannot be only whitespace.

Error bodies use:

```json
{
  "detail": {
    "code": "error_code",
    "message": "Human-readable description"
  }
}
```

Unexpected exceptions are handled by a single 500 JSON response with `internal_server_error`.

## 10. Crop Doctor

The independent image classifier is implemented in `ml/image_classifier/inference.py`.

### Verified Model Configuration

| Property | Verified value |
|---|---|
| Artifact | `models/plant_disease_mobilenetv2_finetuned.keras` |
| Architecture | Fine-tuned MobileNetV2 Keras model |
| Input | `(None, 160, 160, 3)` |
| Output | `(None, 38)` |
| Class mapping | `models/class_names.json` |
| Formats | JPEG, PNG, BMP |
| Maximum upload | 10 MiB |
| Maximum decoded pixels | 12,000,000 |
| Minimum dimensions | 48 px in each dimension |
| Maximum aspect ratio | 4:1 |
| Returned candidates | Top 3 |

The pipeline decodes to RGB, resizes bilinearly to 160 × 160, and feeds TensorFlow float tensors to the model. It does not divide pixel values by 255 or apply any additional image normalization; the model artifact must contain any required preprocessing inside its graph.

The 38 labels come from the checked-in sorted class-name list. The fine-tuned held-out metric artifact reports 38 classes and 8,146 test images.

### Prediction Safety

The response contract:

- reports `uncalibrated_softmax`,
- returns top-k candidates,
- sets `predicted_class` to `null`,
- sets `abstained` to `true`,
- and uses `threshold_not_validated` as the abstention reason.

It additionally flags low resolution, extreme aspect ratio, low light, overexposure, and blurry/low-detail images. It suspects OOD input when entropy is at least 2.4, maximum score is below 0.45, or the blurriness warning is present.

The Crop Doctor endpoint combines optional image bytes, candidate labels, field context, and a Gemini prompt. It is a multimodal response assistant, not a verified diagnosis. It explicitly directs users to local KVK or agricultural expertise and rejects invented treatment doses.

## 11. Dataset and Evaluation Status

### PlantVillage

The repository contains fine-tuned and baseline Keras artifacts and saved held-out test metrics:

| Metric | Fine-tuned artifact | Baseline artifact |
|---|---:|---:|
| Test images | 8,146 | 8,146 |
| Classes | 38 | 38 |
| Accuracy | 97.37% | 94.68% |
| Macro precision | 96.09% | 92.37% |
| Macro recall | 97.12% | 94.77% |
| Macro F1 | 96.52% | 93.22% |
| Weighted F1 | 97.38% | 94.76% |

These are repository-reported historical metrics in `experiments/evaluation_finetuned/test_metrics.json` and `experiments/evaluation/test_metrics.json`. They have not been independently reproduced as part of README verification. They do not establish calibrated probabilities, field robustness, or reliable diagnosis.

The clean repository snapshot does not contain a tracked `datasets/processed/plantvillage_manifest.csv`, despite an earlier research audit referring to one. Therefore, a 54,305/54,304 local manifest row count is not claimed in this README. PlantVillage remains the labeled dataset identified in evaluation artifacts and model documentation.

### PlantDoc and Other Data

<<<<<<< HEAD
*AGROVANTA aims to explore how multilingual language understanding, plant image analysis, and reliable agricultural knowledge retrieval can work together to make digital agricultural assistance more accessible and context-aware.*
=======
The repository contains no verified PlantDoc training manifest or integrated PlantDoc inference workflow. References to PlantDoc in research documents are background or future-evaluation material, not evidence of a completed model dataset integration.

## 12. KCC Knowledge Retrieval

The KCC implementation is a lexical SQLite/FTS5 pilot, not RAG and not semantic/vector search.

The checked-in metadata records a bounded 10,000-record, training-only systematic byte-stratified sample of JudicialMind KCC-Pairs, revision `88ab0a9d6d2bafc1e19fddbbaecd1f06286ce440`. The pilot was retrieved on 2026-10-17; 7,273 of the 10,000 sample records were conservatively flagged for safety review.

Verified pilot facts:

- 10,000 records inserted.
- KCC-Pairs is CC BY-NC-SA 4.0 and non-commercial.
- Original source attribution is the Department of Agriculture and Farmers Welfare Kisan Call Centre.
- All sample rows are marked historical and unverified.
- The implementation uses Unicode tokenization and FTS5/BM25, followed by token-overlap and crop/topic filtering.
- Returned answers preserve source metadata and are labeled historical.
- Safety-category matching may withhold answers but is intentionally incomplete.
- No independent Recall@K or MRR evaluation was completed.
- No current, verified ICAR/KVK advice set is integrated.

The generated SQLite database is absent from the clean repository and must be created by an authorized, explicitly gated ingestion process. See [KCC documentation](knowledge_base/kcc/README.md) and [KCC pilot report](docs/kcc-training-pilot.md).

## 13. Text and Conversation Behavior

The chat agent:

- detects the requested and detected language,
- resolves a crop or season from current and prior text,
- uses regex/heuristic intent and topic classification,
- uses conversation history to resolve follow-ups,
- searches the optional KCC retriever,
- sends established agricultural context and up to 2,048 output tokens to Gemini,
- abstains from chemical dosage, concentration, and mixing instructions,
- and preserves historical references only when the candidate is unflagged.

The implementation includes handling for authentication, quota, timeout, overload, empty output, output-token limits, provider safety blocks, and content filtering.

This is a prompt-and-heuristic orchestration system. It does not provide a proven agricultural answer-quality benchmark or live Gemini verification.

## 14. Research and Evaluation

The exact research title is **Farmer Advisory Chatbot Using Multilingual NLP**.

Primary documentation:

- [Research paper Markdown](research_paper/AGROVANTA_Research_Paper.md)
- [Experimental evaluation protocol](research_paper/experimental_evaluation_protocol.md)
- [Technical evidence audit](research_paper/technical_evidence_audit.md)
- [Research gap and novelty analysis](research_paper/research_gap_and_novelty_analysis.md)

## 15. Testing

Run the Python suite:

```bat
.venv\Scripts\python.exe -m pytest
```

Current clean-workspace verification:

- `93` tests passed.
- `0` failures.
- Runtime: `24.15` seconds.

Frontend:

- `npm ci` was previously verified successful.
- `npm.cmd run build` succeeded.
- Vite completed with a bundle-size warning for chunks larger than 500 kB: `FieldOrbitScene`/the main JS bundle and split chunk behavior. This is a warning, not a build failure.

No live Gemini API request or live browser session is claimed by these test results.

## 16. Limitations

- Image performance is based on offline PlantVillage-style held-out evidence.
- Softmax scores are uncalibrated and may be overconfident.
- There is no validated diagnosis threshold or field OOD calibration.
- KCC results are historical and unverified.
- The 10,000-record pilot is a diagnostic sample, not a full-dataset analysis.
- Retrieval is lexical and not semantically cross-lingual.
- The current language detector is heuristic, not a trained detector.
- Six-language support is a configuration/UI capability; independent multilingual answer quality is not established.
- Live Gemini availability is not guaranteed.
- No verified, current ICAR/KVK crop recommendation database is integrated.
- No voice, offline, or real-time weather service is implemented.

## 17. Future Scope

- Add independently reviewed current agricultural advisory sources.
- Reproduce the held-out image split and report calibration and field robustness.
- Add external PlantDoc or real-world field-image evaluation.
- Improve multilingual routing with a representative labeled dataset.
- Explore retrieval benchmarks with permitted dev/test data.
- Add human-reviewed multilingual answer quality and safety metrics.
- Implement model explainability in the user-facing workflow.
- Add weather and soil-context services only with source provenance.
- Expand voice input and accessibility support.
- Add authentication and role-based API access if deployed beyond local use.

## 18. Security and Responsible Use

- Never commit API keys or `.env` values.
- Keep Gemini credentials in environment variables.
- Preserve the CC BY-NC-SA 4.0 restriction on KCC-Pairs use.
- Do not present historical records as current agricultural advice.
- Do not use model scores as a confirmed diagnosis.
- Do not expose pesticide dosage or chemical mixing instructions.
- Consult a qualified agricultural professional, local KVK, or official agricultural authority for field decisions.
- Use HTTPS and authentication before deploying the API to an internet-facing environment.

## 19. License and Acknowledgements

AGROVANTA source code is licensed under the [MIT License](LICENSE).

The project acknowledges:

- Kisan Call Centre and the Department of Agriculture and Farmers Welfare for the original KCC source,
- JudicialMind for the KCC-Pairs dataset compilation,
- the PlantVillage dataset and project contributors,
- TensorFlow, Keras, FastAPI, React, Vite, and Google GenAI SDK communities,
- and Krishi Vigyan Kendras and agricultural experts as appropriate sources for future verified guidance.
>>>>>>> 2fc5fe1 (docs: finalize AGROVANTA README and dependencies)
