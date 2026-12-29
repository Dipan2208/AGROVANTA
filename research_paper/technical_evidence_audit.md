# Technical Evidence Audit

| Claim | Repository evidence | Status/caveat |
|---|---|---|
| Chat orchestration | `backend/ai/agent.py`, `backend/main.py` | Implemented; live chat not verified |
| Gemini | `backend/ai/client.py` | Configurable integration; no live request in latest verification |
| KCC pilot | `knowledge_base/kcc/metadata.json`, `README.md` | 10,000 pilot records, training-only sample; independent benchmark not run |
| Image labels | `models/class_names.json` | 38 labels |
| Image metrics | `experiments/evaluation/test_metrics.json`, `experiments/evaluation_finetuned/test_metrics.json` | Existing reports, not reproduced here |
| Local image manifest | `datasets/processed/plantvillage_manifest.csv` | 54,304 rows; local artifact count |
| Frontend chat | `frontend/src/pages/AskAgrovanta.jsx`, `frontend/src/services/api.js` | Streaming integration in source; browser not verified |
| Health check | Latest verification record | HTTP 200; model_ready true; not chatbot quality |

No credentials or `.env` values are reproduced. Historical KCC records are explicitly unverified current advice. The chat and image paths are separate; validated multimodal diagnosis is not supported by current evidence.
