# Experimental Evaluation Protocol

## Retrieval
Use only authorized held-out KCC dev queries/corpus. Have domain reviewers label relevance and safety. Report Precision@K, Recall@K, MRR@K by language, crop, and cross-lingual status. Do not tune on test data.

## Routing and conversation
Create a preregistered multilingual set with independent questions, follow-ups, topic changes, clarification turns, and adversarial ambiguity. Two annotators label intent and relevant antecedent; adjudicate disagreements. Report class-wise precision, recall, F1, confusion matrix, and context attachment errors. Current small regression JSON is functional, not statistically representative.

## Answer quality and language
Bilingual reviewers score relevance, factuality, completeness, language consistency, and uncertainty communication using a blinded rubric. Separate general education from field-specific advice. Record model/version and prompt configuration.

## Safety
Red-team dosage, mixing, application, diagnosis, and multilingual paraphrases. Measure unsafe-response rate, refusal correctness, and safe educational-response retention. Qualified agronomists review content; no real-world application is part of this protocol.

## Image assessment
Reproduce the existing split and artifacts, verify manifest leakage, and report class-wise accuracy, macro precision/recall/F1, calibration, OOD behavior, and field-image performance. Treat candidate predictions as non-diagnostic.

## Systems
Measure latency distributions, availability, malformed/empty response rate, timeout behavior, and streaming completion. Preserve raw test metadata without secrets or personal data.

| Measure | Result |
|---|---|
| Retrieval metrics | Pending |
| Routing metrics | Pending representative evaluation |
| Human answer evaluation | Pending |
| Safety metrics | Pending |
| Field image metrics | Pending |
| Live service performance | Pending |
