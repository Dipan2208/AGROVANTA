# Backend MVP: Future Production Hardening

The current backend is a local demonstration MVP. Before exposing it beyond
trusted development use, review the following areas:

- **Access and traffic controls:** Add an appropriate authentication policy,
  rate limits, concurrency limits, request timeouts, and upstream request-body
  limits.
- **Deployment configuration:** Use HTTPS, configure an explicit production
  CORS allowlist, manage secrets outside source control, and document supported
  runtime versions and deployment procedures.
- **Prediction safety:** Calibrate any abstention threshold using validation
  data, then evaluate on independent field images and out-of-scope examples.
  PlantVillage held-out metrics are not field-accuracy claims, and softmax
  scores are not calibrated probabilities.
- **Operations:** Add request IDs, metrics, monitoring, and an operational
  process for model or dependency failures. Logs must not contain uploaded
  image data.
- **Privacy and governance:** Define image retention and deletion policies
  before introducing storage, and verify dataset/model provenance and
  redistribution rights.

These items are intentionally not implemented in the backend MVP.
