<h1 align="center">AGROVANTA</h1>

<h3 align="center">Multilingual AI-Powered Agricultural Advisory Platform</h3>

<p align="center">
  <strong>An AI-assisted agricultural platform bringing together multilingual farming conversations, preliminary plant-health screening, and interactive geospatial crop advisory.</strong>
</p>

<p align="center">
  <a href="https://github.com/Dipan2208/AGROVANTA">
    <img src="https://img.shields.io/badge/Project-AGROVANTA-2E8B57?style=for-the-badge" alt="AGROVANTA">
  </a>
  <img src="https://img.shields.io/badge/Python-Backend-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/React-Frontend-61DAFB?style=for-the-badge&logo=react&logoColor=black" alt="React">
  <img src="https://img.shields.io/badge/TensorFlow-ML-FF6F00?style=for-the-badge&logo=tensorflow&logoColor=white" alt="TensorFlow">
  <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" alt="MIT License">
</p>

<p align="center">
  <a href="#about-the-project">About</a> &middot;
  <a href="#features-and-functional-modules">Modules</a> &middot;
  <a href="#system-architecture">Architecture</a> &middot;
  <a href="#installation">Installation</a> &middot;
  <a href="#research-and-evaluation">Research</a>
</p>

---

<a id="about-the-project"></a>
<h2 align="center"> About the Project</h2>

**AGROVANTA** is a research-oriented AI-assisted agricultural advisory platform developed to explore how multilingual natural language processing, image classification, and knowledge-based retrieval can be combined to make digital agricultural assistance more accessible.

Farmers may face difficulties accessing understandable agricultural information, interpreting visible crop symptoms, and navigating information that is distributed across different sources. AGROVANTA explores a unified interface through which users can interact with an agricultural assistant, upload plant photographs, and access historical agricultural information.

The application integrates a React-based frontend with a FastAPI backend and several independent AI-assisted components. AGROVANTA Atlas and the current Knowledge Centre resource list are frontend-only features backed by bundled data.

### Product Navigation and Core Modules

The homepage presents the platform through the following product names. These names describe user-facing destinations; the technical components underneath them are documented separately.

| Homepage name | Purpose |
|---|---|
| **Ask AGROVANTA** | Multilingual conversational agricultural assistance and follow-up questions |
| **Crop Doctor** | Plant-health assistance using uploaded photographs, Gemini-assisted image-and-text responses, and separate MobileNetV2 candidate classification |
| **AGROVANTA Atlas** | Interactive, India-wide geospatial crop advisory for exploring regional soil profiles, climate conditions, crop suitability, and cultivation stages |
| **Knowledge Centre** | Source-attributed agricultural resources. The separate KCC retrieval API is an optional historical-data pilot and is not currently wired into this page |

The plant-disease classifier is a technical component used within the Crop Doctor experience, not a separate top-level homepage module.

### Project at a Glance

| Component | Implementation |
|---|---|
| Web application | React and Vite |
| Backend services | Python and FastAPI |
| Conversational AI | Google Gemini API |
| Language handling | Unicode-script detection and lexical heuristics |
| Image classification | Fine-tuned MobileNetV2 |
| Classification categories | 38 plant-disease classes |
| Knowledge retrieval | SQLite FTS5 and BM25 |
| Response delivery | REST API and Server-Sent Events |
| Testing | pytest and frontend production build |

> **Research prototype notice:** AGROVANTA is not a certified agricultural advisory or diagnostic service. Image scores are uncalibrated candidate scores, and historical KCC records are not verified current recommendations. Users should consult qualified agricultural professionals before making field-treatment decisions.

---

<h2 align="center"> Problem Statement</h2>

Agriculture depends on timely access to understandable and reliable information. Farmers may need assistance with crop symptoms, agricultural practices, and crop-specific questions, but language barriers and fragmented information sources can make access difficult.

Traditional digital agricultural resources may not offer a single workflow that combines conversational interaction, image-based screening, and retrieval of agricultural information.

AGROVANTA investigates an integrated approach to these challenges.

### Problems Addressed

**1. Language accessibility**

Agricultural information is not always readily accessible to users who prefer regional languages or Romanized forms of communication.

**2. Difficulty interpreting plant symptoms**

Farmers may have difficulty identifying visible crop symptoms and understanding possible disease categories from photographs.

**3. Fragmented agricultural information**

Agricultural information may be distributed across documents, websites, advisory services, and historical question-answer records.

**4. Lack of contextual interaction**

A one-question-one-answer interface may not preserve enough context to understand follow-up questions.

**5. Reliability and safety**

AI-generated information and historical records must be distinguished from verified agricultural recommendations.

### Proposed Approach

AGROVANTA combines multilingual interaction, an experimental image-classification model, Gemini-assisted responses, and an optional historical knowledge retrieval system.

The components remain independently implemented so their capabilities and limitations can be evaluated separately.

---

<h2 align="center"> Project Objectives</h2>

1. Develop an accessible web-based agricultural assistance platform.
2. Support English, Bengali, Hindi, Telugu, Tamil, and Punjabi language codes.
3. Implement language identification using script-level and lexical heuristics.
4. Maintain conversational context for agricultural follow-up questions.
5. Integrate Gemini for agricultural text assistance, translation, and image-based responses.
6. Implement an experimental MobileNetV2 image-classification pipeline.
7. Retrieve historical Kisan Call Centre records using local SQLite FTS5 indexing.
8. Introduce conservative response handling for potentially unsafe agricultural instructions.
9. Document dataset provenance, experimental results, and system limitations.

---

<a id="features-and-functional-modules"></a>
<h2 align="center"> Features and Functional Modules</h2>

## 1. Ask AGROVANTA — Multilingual Agricultural Assistant

The conversational assistant allows users to ask agricultural questions through a natural-language interface.

### Capabilities

- Gemini-assisted agricultural text responses.
- Six supported language codes.
- Language preference stored in browser local storage.
- Script-based and Romanized-language hints.
- Context-aware conversational follow-ups.
- Agricultural intent and topic heuristics.
- Streaming response delivery through Server-Sent Events.
- Machine translation of text.

The chat orchestration layer prepares the user question, language information, relevant context, and conversation history before sending a request to Gemini.

The implementation uses prompt-based orchestration and heuristics rather than a separately trained agricultural NLP model.

## 2. Crop Doctor

Crop Doctor is the plant-health assistance module.

It combines image-and-text assistance through Gemini with an independent plant-image classifier.

### Functional capabilities

- Upload plant photographs.
- Submit an accompanying agricultural question.
- Supply candidate labels and field context to the Gemini-assisted workflow.
- Return AI-generated explanations.
- Display candidate labels from the independent classifier.
- Include image-quality and uncertainty indicators.

The Gemini Crop Doctor response and the independent MobileNetV2 prediction are separate processing paths. Their outputs should not be interpreted as a clinically or agriculturally validated multimodal diagnosis.

### Plant Disease Image Classification (Crop Doctor Component)

The independent classification component uses a fine-tuned MobileNetV2 model.

### Features

- 38 candidate plant-disease classes.
- JPEG, PNG, and BMP image support.
- Top-three candidate scores.
- Image-quality checks.
- Entropy-based uncertainty information.
- OOD suspicion indicators.
- Explicit abstention when a validated prediction threshold is unavailable.

## 4. AGROVANTA Atlas

AGROVANTA Atlas is the platform's interactive, Leaflet.js-based geospatial crop-advisory module. While Ask AGROVANTA supports conversational questions and Crop Doctor provides preliminary leaf-health screening, Atlas supports proactive, location-aware agricultural planning.

### Geographic Scope and Map Layers

The Atlas uses local India state-boundary GeoJSON and a bundled regional crop reference dataset for states and union territories. Its interface presents the available local entries through these fields:

- Regional soil profiles.
- Crop-specific temperature and rainfall ranges.
- Crop suitability and season labels.

The page also shows soil descriptions, humidity and pH ranges, crop varieties, and a six-stage roadmap. These values are static reference content, not live weather or soil measurements.

Users can select a region to explore the cultivation guidance associated with that location.

### Six-Stage Cultivation Roadmap

The regional advisory is organized into six cultivation stages:

1. **Land preparation** — guidance associated with preparing land before cultivation.
2. **Sowing and planting** — information for the crop establishment stage.
3. **Irrigation and water management** — guidance for managing water during cultivation.
4. **Nutrient and fertilizer management** — information related to crop nutrition.
5. **Pest and disease management** — guidance for monitoring and managing crop-health risks.
6. **Harvesting and post-harvest handling** — information for harvest and subsequent handling.

### Multilingual and Localized Experience

Atlas content and interface localization support the platform's six language options:

- English (`en`)
- Hindi (`hi`)
- Bengali (`bn`)
- Telugu (`te`)
- Tamil (`ta`)
- Punjabi (`pa`)

Changing the language is designed to retain the selected region and current map view, so users can switch language without having to restart their regional exploration.

### Atlas Role in the Platform

| Module | Primary interaction |
|---|---|
| Ask AGROVANTA | Ask agricultural questions and continue a conversation |
| Crop Doctor | Upload a plant photograph for preliminary health screening |
| AGROVANTA Atlas | Explore regional agricultural context and a six-stage cultivation roadmap |
| Knowledge Centre | Access agricultural knowledge resources and historical retrieval where enabled |

Atlas is documented here as a user-facing module. The six-stage roadmap and regional layers describe the advisory organization; they should not be interpreted as a claim that every recommendation is live, sensor-driven, or independently validated for every field.

## 5. Knowledge Centre — KCC Historical Retrieval Pilot

The Knowledge Centre page currently presents source-attributed resources from a small frontend data list. Separately, the backend includes an optional local KCC-Pairs historical retrieval endpoint; this pilot is not currently connected to the Knowledge Centre page.

### Knowledge Centre page

- Search and topic filters for the listed resources.
- Source organisation, source link, and available date metadata.

### Optional KCC retrieval API

- Local SQLite database.
- FTS5 full-text search.
- BM25 ranking.
- Metadata-based filtering.
- Crop and topic filtering.
- Historical source attribution.
- Conservative withholding of records matching configured safety categories.

This component is a lexical retrieval system, not a semantic vector database or a complete production RAG system.

## 6. Web Application

The header navigation links to Home, Crop Doctor, Ask AGROVANTA, AGROVANTA Atlas, Knowledge Centre, and About. Their route components are `Home`, `PlantHealth`, `AskAgrovanta`, `CropAdvisory`, `KnowledgeCentre`, and `About` respectively.

It uses React, Vite, routing, and reusable interface components.

---

<h2 align="center"> Multilingual Language Support</h2>

AGROVANTA defines the following language codes:

| Language Code | Language |
|---|---|
| `en` | English |
| `bn` | Bengali |
| `hi` | Hindi |
| `te` | Telugu |
| `ta` | Tamil |
| `pa` | Punjabi |

### Language Detection Mechanism

The current implementation uses lightweight Unicode-script analysis and lexical heuristics.

Its processing includes:

1. Counting characters belonging to supported Indic scripts.
2. Identifying Devanagari, Bengali, Gurmukhi, Tamil, and Telugu characters.
3. Treating Latin-script text as English unless multiple Romanized-language hints match.
4. Applying limited Romanized lexical hint lists.
5. Detecting certain mixed-script inputs as code-switched.

### Important Implementation Limitation

This is not a dedicated trained multilingual language detector.

The presence of six language codes in the interface does not establish equivalent language understanding or answer quality across all six languages. Repository routing artifacts show mixed and incomplete performance outside English.

---

<a id="system-architecture"></a>
<h2 align="center"> System Architecture</h2>

AGROVANTA combines a React frontend with a FastAPI backend. Chat, translation, Crop Doctor requests, image inference, and optional KCC retrieval use backend endpoints. AGROVANTA Atlas reads bundled frontend reference data and local GeoJSON directly; it does not call a backend route. The Knowledge Centre page currently uses a small frontend resource list, separate from the optional KCC retrieval endpoint.

### High-Level Architecture

```mermaid
flowchart LR
    USER["User"] --> WEB["React + Vite frontend"]

    subgraph FRONTEND["Frontend routes and modules"]
        WEB --> ASK["Ask AGROVANTA"]
        WEB --> DOCTOR["Crop Doctor"]
        WEB --> ATLAS["AGROVANTA Atlas"]
        WEB --> CENTRE["Knowledge Centre"]
        ATLAS --> MAP["React Leaflet + local GeoJSON"]
        ATLAS --> DATA["Bundled regional crop reference data"]
        CENTRE --> RESOURCES["Source-attributed resource list"]
    end

    ASK --> API["FastAPI backend"]
    DOCTOR --> API
    API --> CHAT["Chat orchestration, language and intent heuristics"]
    CHAT --> GEMINI["Google Gemini API"]
    API --> TRANSLATE["Translation service"]
    TRANSLATE --> GEMINI
    API --> CROP["Crop Doctor Gemini workflow"]
    CROP --> GEMINI
    API --> INFER["Image inference service"]
    INFER --> MODEL["Fine-tuned MobileNetV2, 38 classes"]
    API --> KCC["Optional KCC-Pairs retrieval service"]
    KCC --> SQLITE["Local SQLite FTS5 / BM25 database"]

    API --> WEB
    GEMINI --> API
```

### Architectural Responsibilities

| Layer | Responsibility |
|---|---|
| Presentation | User interaction, language preference, image upload, and response display |
| API | Request validation and service routing |
| NLP | Language and intent heuristics |
| Conversational AI | Gemini-assisted response generation for Ask AGROVANTA |
| Crop Doctor | Gemini-assisted image-and-text response plus independent plant-image candidate classification |
| AGROVANTA Atlas | Frontend-only map, bundled regional reference data, and six-stage roadmap |
| Knowledge Centre | Frontend resource list with source links |
| Optional KCC retrieval | Historical lexical search through SQLite FTS5 and BM25 |
| Safety | Uncertainty communication and conservative response handling |

### Request Processing

**Text conversation**

User question → language handling → intent/context preparation → Gemini request → response handling → frontend.

**Plant-image screening**

Image upload → file validation → RGB decoding → resizing → MobileNetV2 inference → candidate scores and warnings → frontend.

**Historical retrieval**

Agricultural question → tokenization → FTS5 search → BM25 ranking → metadata filtering → historical candidate response.

**AGROVANTA Atlas**

Open Atlas, select a region and crop, then review local reference ranges, soil descriptions, varieties, and the six-stage roadmap. The map and crop information come from bundled static data.

### User Workflow

```mermaid
flowchart TD
    USER["User opens AGROVANTA"] --> MODULE{"Choose a module"}

    MODULE --> ASK["Ask AGROVANTA"]
    ASK --> QUESTION["Enter a question and select a reply language"]
    QUESTION --> CHATAPI["POST /api/v1/chat/stream"]
    CHATAPI --> ORCH["Language and intent heuristics; conversation context"]
    ORCH --> GEMINI["Gemini response generation"]
    GEMINI --> STREAM["Stream response to the chat"]

    MODULE --> DOCTOR["Crop Doctor"]
    DOCTOR --> PHOTO["Upload plant photograph and add context"]
    PHOTO --> PREDICT["POST /api/v1/predict"]
    PHOTO --> ANALYZE["POST /api/v1/crop-doctor/analyze"]
    PREDICT --> CANDIDATES["Candidate classes, scores, and image warnings"]
    ANALYZE --> EXPLANATION["Gemini-assisted image-and-text response"]
    CANDIDATES --> REVIEW["Review both outputs with uncertainty"]
    EXPLANATION --> REVIEW

    MODULE --> ATLAS["AGROVANTA Atlas"]
    ATLAS --> LOCAL["Explore local map and bundled regional crop data"]
    LOCAL --> ROADMAP["Review crop details and six-stage roadmap"]

    MODULE --> CENTRE["Knowledge Centre"]
    CENTRE --> SEARCH["Search or filter listed resources"]
    SEARCH --> SOURCE["Open the attributed source"]

    KCCUSER["Separate optional API caller"] --> KCCAPI["POST /api/v1/ask"]
    KCCAPI --> RETRIEVE["SQLite FTS5 and BM25 historical candidates"]
    RETRIEVE --> KCCNOTE["Historical, unverified records; not connected to the page"]
```

<h2 align="center"> Technology Stack</h2>

| Category | Technology |
|---|---|
| Frontend | React, Vite, React Router |
| UI and Visualization | CSS, Lucide, Framer Motion, Leaflet |
| Backend | Python, FastAPI, Pydantic |
| ASGI Server | Uvicorn |
| AI Provider | Google GenAI SDK, Gemini |
| NLP | Unicode-script detection and lexical/regex heuristics |
| Deep Learning | TensorFlow, Keras, MobileNetV2 |
| Image Processing | Pillow, TensorFlow image operations, OpenCV |
| Data Processing | NumPy, Pandas |
| Evaluation | scikit-learn |
| Retrieval | SQLite FTS5, BM25 |
| Testing | pytest |
| Version Control | Git, GitHub |

### Verified Development Environment

| Component | Version |
|---|---|
| Python | 3.14.2 |
| TensorFlow | 2.22.0 |
| NumPy | 2.3.5 |
| Node.js | 24.15.0 |
| npm | 12.0.2 |
| pytest | 9.2.0 |

---

<h2 align="center"> Repository Structure</h2>

```text
AGROVANTA/
│
├── backend/
│   ├── main.py
│   └── ai/
│       ├── agent.py
│       ├── client.py
│       ├── prompts.py
│       ├── safety.py
│       └── schemas.py
│
├── docs/
│   ├── AGROVANTA_Project_Memo.docx
│   ├── backend-production-hardening.md
│   └── kcc-training-pilot.md
│
├── experiments/
│   ├── evaluation/
│   ├── evaluation_finetuned/
│   └── gradcam/
│
├── frontend/
│   ├── public/
│   ├── src/
│   ├── .env.example
│   ├── package.json
│   └── vite.config.js
│
├── knowledge_base/
│   └── kcc/
│
├── ml/
│   ├── image_classifier/
│   └── multilingual_nlp/
│
├── models/
│
├── research/
│   └── experiments/
│
├── research_evaluation/
│
├── research_paper/
│
├── tests/
│
├── LICENSE
├── requirements.txt
└── README.md
```

The clean repository snapshot does not contain tracked `datasets/` or `notebooks/` directories. The generated KCC SQLite database is also not included.

---

<a id="installation"></a>
<h2 align="center"> Installation</h2>

The following instructions use Windows CMD.

### Prerequisites

- Python 3.14
- Node.js and npm
- Git
- Google Gemini API key for Gemini-backed functionality

### Step 1: Clone the Repository

```cmd
git clone https://github.com/Dipan2208/AGROVANTA.git
cd AGROVANTA
```

### Step 2: Create a Virtual Environment

```cmd
py -3.14 -m venv .venv
.venv\Scripts\activate.bat
```

Upgrade pip:

```cmd
python -m pip install --upgrade pip
```

### Step 3: Install Backend Dependencies

```cmd
python -m pip install -r requirements.txt
```

The root requirements pin TensorFlow 2.22.0 and NumPy 2.3.5.

### Step 4: Configure Environment Variables

Create a `.env` file in the repository root.

```env
GEMINI_API_KEY=your_api_key
GEMINI_MODEL=your_primary_model
GEMINI_FALLBACK_MODELS=optional_fallback_models
```

| Variable | Description |
|---|---|
| `GEMINI_API_KEY` | Gemini provider credential |
| `GEMINI_MODEL` | Primary Gemini model |
| `GEMINI_FALLBACK_MODELS` | Optional comma-separated fallback model names |

The client uses a 45-second timeout, temperature 0.45, and a default maximum output of 1,800 tokens for general calls. Chat and Crop Doctor may request different output limits.

Never commit the `.env` file or expose API credentials.

### Step 5: Optional KCC Configuration

KCC retrieval is disabled unless explicitly enabled.

```env
AGROVANTA_KCC_NONCOMMERCIAL_ONLY=true
AGROVANTA_KCC_DATABASE=C:\absolute\path\to\kcc.sqlite3
```

The generated SQLite database is not included in the clean repository.

### Step 6: Configure the Frontend

```cmd
cd frontend
copy .env.example .env
```

Set the API base URL:

```env
VITE_API_BASE_URL=http://127.0.0.1:8001
```

### Step 7: Install Frontend Dependencies

From the `frontend` directory:

```cmd
npm ci
```

---

<h2 align="center"> Running the Application</h2>

### Start the Backend

From the repository root with the virtual environment activated:

```cmd
uvicorn backend.main:app --host 127.0.0.1 --port 8001 --reload
```

The FastAPI application is exposed as `backend.main:app`.

Port 8001 matches the frontend API configuration. Uvicorn's default port is 8000, so the explicit port argument is important.

### Start the Frontend

Open a second CMD window:

```cmd
cd C:\25BCE7324\AGROVANTA\frontend
npm run dev
```

Vite normally serves the frontend on port 5173.

### Application URLs

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend root | http://127.0.0.1:8001/ |
| Health | http://127.0.0.1:8001/health |
| Swagger UI | http://127.0.0.1:8001/docs |
| ReDoc | http://127.0.0.1:8001/redoc |
| OpenAPI JSON | http://127.0.0.1:8001/openapi.json |

---

<h2 align="center"> API Documentation</h2>

The FastAPI backend exposes endpoints for conversational AI, translation, plant-image inference, Crop Doctor, and historical KCC retrieval.

### Endpoint Reference

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Application welcome information |
| GET | `/health` | Process and model readiness |
| POST | `/api/v1/predict` | Plant-image candidate classification |
| GET | `/api/v1/inference/stats` | Saved held-out evaluation statistics |
| POST | `/api/v1/ask` | Historical KCC candidate retrieval |
| GET | `/api/v1/chat/status` | Gemini configuration status |
| POST | `/api/v1/crop-doctor/analyze` | Gemini-assisted Crop Doctor |
| POST | `/api/v1/translate` | Text translation |
| POST | `/api/v1/chat` | Non-streaming conversational AI |
| POST | `/api/v1/chat/stream` | Streaming conversational AI |

### Chat API

`POST /api/v1/chat`

Accepts a structured `AskRequest` containing the question, language information, optional crop and location context, and conversation history.

### Streaming Chat API

`POST /api/v1/chat/stream`

Returns Server-Sent Events with event types:

- `token`
- `complete`
- `error`

### Image Prediction API

`POST /api/v1/predict`

Accepts multipart image input and returns:

- Candidate labels.
- Candidate scores.
- Image-quality warnings.
- Entropy and OOD suspicion metadata.
- Abstention information.

### Crop Doctor API

`POST /api/v1/crop-doctor/analyze`

Accepts an optional image and form fields such as:

- `question`
- `answer_language`
- `candidate_labels`
- `field_context`

### Translation API

`POST /api/v1/translate`

Accepts text, optional source-language information, and a target language.

### KCC Retrieval API

`POST /api/v1/ask`

Accepts agricultural query information and returns historical retrieval candidates where available.

### Request Validation

The chat request supports fields including:

`question`, `original_question`, `answer_language`, `language`, `query_language`, `crop`, `state`, `district`, `season`, `category`, `query_type`, and `conversation_history`.

The question must contain 1–800 non-whitespace characters. Conversation history is limited to 12 messages.

### Error Handling

The backend uses structured error responses.

```json
{
  "detail": {
    "code": "error_code",
    "message": "Human-readable description"
  }
}
```

Common HTTP statuses include:

| Status | Meaning |
|---|---|
| 400 | Invalid or empty request |
| 413 | Upload exceeds size limit |
| 415 | Unsupported file type |
| 500 | Unexpected backend failure |
| 503 | Required service or model unavailable |

No API routes currently require authentication. CORS is restricted to configured local development origins on ports 3000 and 5173.

---

<h2 align="center"> Crop Doctor and Image Classification</h2>

The image-related implementation contains two independent components:

1. Gemini-assisted image-and-text Crop Doctor responses.
2. MobileNetV2-based plant-image candidate classification.

### Model Configuration

The inference implementation is located at:

`ml/image_classifier/inference.py`

| Property | Value |
|---|---|
| Architecture | Fine-tuned MobileNetV2 |
| Model artifact | `models/plant_disease_mobilenetv2_finetuned.keras` |
| Input shape | `(None, 160, 160, 3)` |
| Output shape | `(None, 38)` |
| Class mapping | `models/class_names.json` |
| Formats | JPEG, PNG, BMP |
| Maximum upload | 10 MiB |
| Maximum decoded pixels | 12,000,000 |
| Minimum dimensions | 48 px per dimension |
| Maximum aspect ratio | 4:1 |
| Returned candidates | Top 3 |

### Inference Workflow

1. Receive the uploaded photograph.
2. Validate the file type and image dimensions.
3. Decode the image into RGB format.
4. Resize it using bilinear interpolation to 160 × 160.
5. Convert it to a TensorFlow float tensor.
6. Run inference through the fine-tuned model.
7. Extract the top-three candidate labels and scores.
8. Add image-quality and uncertainty information.
9. Return the candidate response to the API caller.

The current implementation does not divide pixel values by 255 or apply additional image normalization outside the model graph.

### Prediction Safety

The classifier currently reports:

- `uncalibrated_softmax` scores.
- Top-three candidate labels.
- `predicted_class = null`.
- `abstained = true`.
- `threshold_not_validated` as the abstention reason.

Quality checks include low resolution, extreme aspect ratio, low lighting, overexposure, and blurry or low-detail images.

OOD suspicion is raised using configured entropy, maximum-score, and image-quality conditions.

**The output is a candidate-class screening result, not a confirmed plant disease diagnosis.**

---

<h2 align="center"> Dataset and Model Evaluation</h2>

### PlantVillage Evaluation

The repository contains baseline and fine-tuned Keras model artifacts and saved held-out evaluation statistics.

The following values are reported in the repository's historical evaluation artifacts:

| Metric | Fine-tuned Model | Baseline Model |
|---|---:|---:|
| Test images | 8,146 | 8,146 |
| Classes | 38 | 38 |
| Accuracy | 97.37% | 94.68% |
| Macro Precision | 96.09% | 92.37% |
| Macro Recall | 97.12% | 94.77% |
| Macro F1 | 96.52% | 93.22% |
| Weighted F1 | 97.38% | 94.76% |

**Evaluation artifacts:**

```text
experiments/evaluation_finetuned/test_metrics.json
experiments/evaluation/test_metrics.json
```

These are repository-reported historical results and have not been independently reproduced as part of this README verification.

They do not establish probability calibration, field robustness, or reliable diagnosis in real-world conditions.

### PlantDoc and Other Data

The clean repository does not contain a verified PlantDoc training manifest or an integrated PlantDoc inference workflow.

References to PlantDoc in research documentation should be treated as background or future-evaluation material rather than proof of completed dataset integration.

---

<h2 align="center"> KCC Knowledge Retrieval</h2>

The KCC module is an optional local historical agricultural question-answer retrieval pilot.

It uses SQLite FTS5 and BM25 rather than a vector database or semantic embedding-based retrieval system.

### Retrieval Workflow

1. Receive an agricultural query.
2. Tokenize and process the text.
3. Search the local FTS5 index.
4. Rank candidate records using BM25.
5. Apply available crop, topic, and metadata filters.
6. Apply configured safety-category checks.
7. Return eligible historical candidates with source metadata.

### Pilot Information

The repository's checked-in metadata describes a bounded 10,000-record training-only systematic byte-stratified sample of JudicialMind KCC-Pairs.

| Property | Information |
|---|---|
| Dataset | JudicialMind KCC-Pairs |
| Sample size | 10,000 records |
| Search technology | SQLite FTS5 |
| Ranking | BM25 |
| Original source | Department of Agriculture and Farmers Welfare, Kisan Call Centre |
| License | CC BY-NC-SA 4.0 |
| Pilot retrieval date | 17 October 2026 |
| Safety-review flags | 7,273 records |

### Limitations

- Records are historical and unverified.
- Retrieval is lexical, not semantic or vector-based.
- Cross-lingual semantic retrieval is not established.
- Safety matching is conservative but incomplete.
- No independent Recall@K or MRR evaluation has been completed.
- No current verified ICAR/KVK recommendation database is integrated.
- The generated SQLite database is not included in the clean repository.

Further reading:

- [KCC documentation](knowledge_base/kcc/README.md)
- [KCC pilot report](docs/kcc-training-pilot.md)

---

<h2 align="center"> Multilingual NLP and Conversational Processing</h2>

The conversational system combines language heuristics, agricultural intent handling, contextual information, and Gemini-assisted response generation.

### Processing Stages

| Stage | Description |
|---|---|
| Input | Receive the user's agricultural question |
| Language handling | Detect requested and probable input language |
| Context resolution | Resolve available crop, season, and conversational context |
| Intent handling | Apply heuristic agricultural intent and topic classification |
| Knowledge retrieval | Retrieve optional historical KCC candidates |
| Prompt preparation | Prepare the question and available context |
| AI generation | Send the request to Gemini |
| Safety handling | Apply response restrictions and provider error handling |
| Output | Return normal or streaming response |

### Provider Error Handling

The implementation includes handling for authentication failures, quota restrictions, timeouts, overload, empty output, output-token limits, provider safety blocks, and content filtering.

This is a prompt-and-heuristic orchestration system. Automated test results do not establish live Gemini availability or validated agricultural answer quality.

---

<h2 align="center"> Testing and Verification</h2>

### Backend Tests

Run from the repository root:

```cmd
.venv\Scripts\python.exe -m pytest
```

### Frontend Installation and Build

```cmd
cd frontend
npm ci
npm.cmd run build
```

### Verification Scope

No test suite or frontend build was run while preparing this README. Passing automated tests would not establish live Gemini functionality, production deployment readiness, field-level diagnosis accuracy, or statistically validated multilingual answer quality.

---

<a id="research-and-evaluation"></a>
<h2 align="center"> Research and Evaluation</h2>

**Research Title:** Farmer Advisory Chatbot Using Multilingual NLP

This is the title of the research work; the user-facing product is presented on the homepage as **AGROVANTA**, with Ask AGROVANTA, Crop Doctor, AGROVANTA Atlas, and Knowledge Centre as its navigation destinations.

The research explores the integration of multilingual interaction, experimental plant-image classification, and agricultural knowledge retrieval within a unified farmer-facing application.

### Research Documentation

| Document | Description |
|---|---|
| [Research Paper](research_paper/AGROVANTA_Research_Paper.md) | Main research manuscript |
| [Evaluation Protocol](research_paper/experimental_evaluation_protocol.md) | Experimental evaluation methodology |
| [Technical Evidence Audit](research_paper/technical_evidence_audit.md) | Technical evidence and implementation review |
| [Research Gap and Novelty Analysis](research_paper/research_gap_and_novelty_analysis.md) | Research motivation and novelty analysis |
| [Project Memo](docs/AGROVANTA_Project_Memo.docx) | Project documentation |

The research distinguishes implemented functionality from repository-reported experimental results and future work. Claims of field-level agricultural validation require appropriate independent evaluation.

---

<h2 align="center"> Limitations</h2>

1. Image evaluation is based on offline PlantVillage-style held-out evidence.
2. Softmax scores are uncalibrated.
3. No validated diagnosis threshold or field-level OOD calibration is established.
4. Historical KCC records are not verified current recommendations.
5. The 10,000-record KCC sample is a bounded pilot.
6. Retrieval is lexical rather than semantic or vector-based.
7. Language detection uses heuristics rather than a trained detector.
8. Six-language interface support does not establish equal response quality across languages.
9. Gemini availability depends on provider access and configuration.
10. No verified current ICAR/KVK agricultural recommendation database is integrated.
11. Voice interaction, offline operation, and real-time weather services are not implemented.

---

<h2 align="center"> Future Scope</h2>

Potential future improvements include:

- Integration of independently reviewed, current agricultural advisory sources.
- Reproducible image-classification experiments and documented data splits.
- Probability calibration and real-world field-image evaluation.
- External PlantDoc and field-image testing.
- Better multilingual routing using representative labeled datasets.
- Retrieval evaluation using permitted development and test data.
- Human-reviewed multilingual answer-quality and safety metrics.
- Model explainability in the user-facing workflow.
- Weather and soil context with reliable source provenance.
- Voice interaction and accessibility improvements.
- Authentication and role-based access for internet-facing deployments.

---

<h2 align="center"> Security and Responsible Use</h2>

- Never commit API keys, credentials, or `.env` values.
- Store Gemini credentials in environment variables.
- Respect the CC BY-NC-SA 4.0 license of KCC-Pairs.
- Do not present historical KCC records as current agricultural advice.
- Do not interpret image-classification scores as confirmed diagnoses.
- Do not provide unverified pesticide dosage or chemical-mixing instructions.
- Consult qualified agricultural professionals, local KVKs, or official agricultural authorities for field decisions.
- Use HTTPS, authentication, and appropriate production security controls before exposing the API publicly.

---

<h2 align="center"> License</h2>

AGROVANTA source code is distributed under the [MIT License](LICENSE).

Third-party datasets, models, and external resources may have separate license and attribution requirements. The source-code license does not override those terms.

---

<h2 align="center"> Acknowledgements</h2>

The project acknowledges:

- **Kisan Call Centre** and the Department of Agriculture and Farmers Welfare for the original KCC source.
- **JudicialMind** for the KCC-Pairs dataset compilation.
- **PlantVillage** and its contributors for the plant-disease image dataset.
- The TensorFlow and Keras communities.
- The FastAPI, React, and Vite communities.
- The Google GenAI SDK community.
- Krishi Vigyan Kendras and agricultural experts as important sources for future independently verified agricultural guidance.

---

<h2 align="center"> AGROVANTA</h2>

<p align="center">
  <strong>Ask smarter. Explore regions. Understand crop health. Support better-informed farming.</strong>
</p>

<p align="center">
  <em>Built as a research-oriented project in Computer Science and Engineering.</em>
</p>
