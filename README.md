<h1 align="center">AGROVANTA</h1>
<h3 align="center">Farmer Advisory Chatbot Using Multilingual NLP</h3>

<p align="center">
  <strong>An AI-powered agricultural assistance system integrating multilingual natural language processing, plant disease image classification, and knowledge-based agricultural advisory.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Project-Research%20%26%20Development-315C3B" />
  <img src="https://img.shields.io/badge/Domain-AI%20%2F%20ML-557A46" />
  <img src="https://img.shields.io/badge/Deep%20Learning-MobileNetV2-6B8E23" />
  <img src="https://img.shields.io/badge/Status-In%20Development-D69E36" />
</p>

---

## 1. Project Overview

AGROVANTA is a research-oriented agricultural advisory platform designed to make agricultural information more accessible through artificial intelligence.

The system aims to combine multilingual text-based query understanding with image-based plant disease classification. Farmers can interact with the platform by describing crop-related problems, uploading images of affected plants, or providing both forms of input.

The proposed system processes textual queries to identify the language, intent, crop names, and relevant symptoms. Uploaded plant images are analysed using a deep learning model to identify potential disease categories. These outputs are intended to be combined to retrieve relevant information from a curated agricultural knowledge base and generate context-aware responses.

The project places particular emphasis on multilingual accessibility, text–image context integration, reliable information retrieval, and uncertainty handling.

## 2. Internship Programme

This project is being developed as part of:

**IIIT Allahabad – Winter Internship & Project Certificate Programme on Deep Learning Technology and Applications (DeLTA 2026).**

The internship focuses on applying deep learning concepts to a practical agricultural problem through dataset preparation, model development, experimentation, system integration, and research documentation.

## 3. Problem Statement

Farmers frequently face difficulties accessing reliable and understandable agricultural information because of:

- Language barriers between farmers and existing digital advisory platforms.
- Limited access to agricultural experts and timely guidance.
- Difficulty identifying crop diseases from visible symptoms.
- Lack of contextual information when using image-only disease classification systems.
- Fragmented agricultural information across different sources.

Text-based advisory systems may not adequately interpret visual crop symptoms, while image classifiers generally do not consider the farmer's description or surrounding context.

AGROVANTA explores an integrated approach that combines textual and visual information to improve the relevance of agricultural guidance.

## 4. Research Objectives

The primary objectives are:

1. Develop a multilingual interface for agricultural question answering.
2. Implement language identification and agricultural query processing.
3. Extract relevant agricultural entities such as crop names, diseases, and symptoms.
4. Develop a deep learning-based plant disease image classification component.
5. Integrate textual information and visual predictions for context-aware retrieval.
6. Build a curated agricultural knowledge base using reliable sources.
7. Generate responses with supporting information and source references.
8. Incorporate uncertainty handling to reduce the risk of presenting unreliable predictions as confirmed diagnoses.

## 5. Proposed System Architecture

The proposed workflow consists of the following components:

```text
              FARMER / WEB INTERFACE
                       |
             Text Query / Plant Image
                       |
             INPUT PROCESSING LAYER
                 /           \
                /             \
       TEXT PROCESSING     IMAGE ANALYSIS
       - Language ID       - Image validation
       - Normalisation     - Image preprocessing
       - Intent detection  - Disease classification
       - Entity extraction - Prediction scores
                \             /
                 \           /
              CONTEXT INTEGRATION
                       |
             AGRICULTURAL KNOWLEDGE
                   RETRIEVAL
                       |
            CONTEXT-AWARE RESPONSE
                       |
             MULTILINGUAL OUTPUT
                       |
                FARMER ADVISORY
```

The architecture is designed to support both text-only and image-assisted queries. The integrated workflow will be evaluated against individual input approaches to investigate whether combining textual and visual context improves retrieval relevance.

## 6. Core Components

### A. Multilingual Query Processing

The proposed NLP component will process agricultural questions through:

- Language identification.
- Text normalisation.
- Intent classification.
- Agricultural entity extraction.
- Crop, disease, and symptom identification.

The initial research scope focuses on English and Hindi, with an additional Indian language considered according to implementation feasibility.

### B. Plant Disease Image Classification

AGROVANTA includes a deep learning-based image classification component using MobileNetV2.

The model analyses uploaded plant images and predicts the corresponding class from its trained categories.

**Current model:** Fine-tuned MobileNetV2  
**Input dimensions:** 160 × 160 × 3  
**Output classes:** 38  
**Dataset:** PlantVillage

**Held-out PlantVillage test results:**

| Evaluation Metric | Result |
|---|---:|
| Accuracy | 97.37% |
| Macro Precision | 96.09% |
| Macro Recall | 97.12% |
| Macro F1-score | 96.52% |
| Weighted F1-score | 97.38% |

These results represent evaluation on a held-out PlantVillage dataset split. They should not be interpreted as equivalent to real-world field performance or expert-confirmed disease diagnosis.

### C. Text–Image Context Integration

The proposed integration layer will combine information extracted from a farmer's textual description with visual predictions from the image classification model.

For example, a farmer may upload an image of a tomato leaf and describe the visible symptoms. The system can use both the textual symptoms and predicted image category to identify more relevant agricultural information.

### D. Agricultural Knowledge Retrieval

The system is intended to use a curated knowledge base containing agricultural information from reliable sources, including:

- Indian Council of Agricultural Research (ICAR).
- Krishi Vigyan Kendras (KVKs).
- Agricultural universities.
- Government agricultural publications.
- Relevant research literature.

Retrieved information will be used to support responses with relevant source references.

### E. Response Generation and Uncertainty Handling

The response layer is designed to:

- Provide understandable agricultural guidance.
- Support the selected language.
- Use retrieved agricultural information as supporting context.
- Request additional information when the query is unclear.
- Handle uncertain image predictions carefully.
- Avoid presenting model predictions as confirmed diagnoses.

## 7. Datasets

| Dataset | Purpose |
|---|---|
| PlantVillage | Primary dataset for plant disease image classification |
| PlantDoc | Additional dataset for studying performance on more field-like plant images |
| Agricultural QA resources | Research and development of multilingual agricultural question answering |
| Curated agricultural documents | Knowledge retrieval and source-grounded responses |

**PlantVillage:** The commonly reported dataset contains approximately 54,306 images across 38 categories, including healthy and diseased plant classes. The current local processed manifest contains 54,305 images across 38 classes.

**PlantDoc:** Considered for additional evaluation under more varied image conditions.

Dataset availability, licensing, class consistency, and suitability for evaluation will be considered before integration.

## 8. Model Development and Evaluation

The current image classification workflow includes:

- Dataset inspection and class distribution analysis.
- Image preprocessing and validation.
- Stratified training, validation, and test splitting.
- Transfer learning using MobileNetV2.
- Fine-tuning for plant disease classification.
- Held-out test evaluation.
- Confusion matrix and class-wise metric analysis.
- Grad-CAM-based qualitative model inspection.

### Evaluation Strategy

The proposed complete system will be evaluated across multiple dimensions.

| Component | Evaluation Measures |
|---|---|
| Language identification | Accuracy |
| Intent classification | Macro-F1 |
| Entity extraction | Precision, Recall, F1 |
| Image classification | Accuracy, Precision, Recall, F1 |
| Knowledge retrieval | Relevance and source consistency |
| Integrated system | Response relevance and language consistency |
| Uncertainty handling | Behaviour on unclear or low-confidence inputs |

A comparison of text-only, image-only, and combined-input approaches is planned to investigate the contribution of multimodal context.

## 9. Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Deep Learning | TensorFlow, Keras |
| Image Classification | MobileNetV2 |
| Data Processing | NumPy, Pandas |
| Machine Learning | Scikit-learn |
| Image Processing | Pillow, OpenCV |
| Backend | FastAPI |
| API Server | Uvicorn |
| Frontend | Planned web interface |
| Version Control | Git, GitHub |

The technology stack may evolve as the research prototype develops.

## 10. Repository Structure

```text
AGROVANTA/
│
├── backend/
│   └── API and application logic
│
├── datasets/
│   └── Dataset preparation and metadata
│
├── docs/
│   └── Project documentation
│
├── experiments/
│   └── Model experiments
│
├── frontend/
│   └── Web interface
│
├── knowledge_base/
│   └── Agricultural reference material
│
├── ml/
│   └── Machine learning components
│
├── models/
│   └── Trained model artifacts
│
├── notebooks/
│   └── Research and experimentation notebooks
│
├── research/
│   └── Research proposal and evaluation reports
│
├── tests/
│   └── Automated tests
│
├── requirements.txt
├── .gitignore
└── README.md
```

The directory structure represents the current project organisation. Individual components are being implemented progressively.

## 11. Research References

The following publications provide the research foundation for relevant components of AGROVANTA:

1. S. P. Mohanty, D. P. Hughes, and M. Salathe, “Using deep learning for image-based plant disease detection,” *Frontiers in Plant Science*, vol. 7, Art. no. 1419, 2016. DOI: [10.3389/fpls.2016.01419](https://doi.org/10.3389/fpls.2016.01419).

2. D. Singh, N. Jain, P. Jain, P. Kayal, S. Kumawat, and N. Batra, “PlantDoc: A dataset for visual plant disease detection,” in *Proceedings of the 7th ACM IKDD CoDS and 25th COMAD*, 2020, pp. 249–253. DOI: [10.1145/3371158.3371196](https://doi.org/10.1145/3371158.3371196).

3. A. Kaur et al., “Leveraging synthetic data for question answering with multilingual LLMs in the agricultural domain,” arXiv:2507.16974, 2025.

4. J. Gala et al., “IndicTrans2: Towards high-quality and accessible machine translation models for all 22 scheduled Indian languages,” *Transactions on Machine Learning Research*, 2023.

5. J. Karthick, M. Bhargav Reddy, L. C. Karthick, and A. Eswari, “Farm Sage: Multilingual agricultural Q&A assistant and plant leaf disease detection,” in *Proceedings of the IEEE 10th International Conference on Smart Structures and Systems (ICSSS)*, 2025. DOI: [10.1109/ICSSS66939.2025.11346384](https://doi.org/10.1109/ICSSS66939.2025.11346384).

These works provide background for plant disease classification, agricultural datasets, multilingual question answering, and Indian-language processing. They are supporting literature references and are not presented as the sole base paper for the project.

## 12. Development Roadmap

| Phase | Work |
|---|---|
| Phase 1 | Research foundation, literature review, and problem formulation |
| Phase 2 | Dataset preparation and image classification |
| Phase 3 | Multilingual NLP and query processing |
| Phase 4 | Agricultural knowledge base and retrieval |
| Phase 5 | Text–image context integration |
| Phase 6 | FastAPI backend and web interface |
| Phase 7 | System evaluation, testing, and documentation |

### Planned Enhancements

- Retrieval-Augmented Generation (RAG) with source references.
- Improved multilingual NLP.
- Additional Indian language support.
- Grad-CAM visual explanations.
- Voice-based interaction.
- Weather-aware agricultural context.
- More extensive field-image evaluation.
- Performance, security, and reliability improvements.

These are planned enhancements and should not be considered implemented features until their development and testing are complete.

## 13. Current Development Status

**Completed / available**

- Research proposal and initial system architecture.
- PlantVillage dataset preparation.
- Stratified dataset splitting.
- MobileNetV2 transfer learning and fine-tuning.
- Held-out image classification evaluation.
- Grad-CAM qualitative analysis.
- Model inference component and integration tests.
- Initial GitHub repository setup.

**Under development / planned**

- Multilingual NLP pipeline.
- Agricultural knowledge retrieval.
- Text–image context integration.
- Complete farmer-facing web interface.
- Integrated system evaluation.
- Additional language and field-image testing.

## 14. Limitations and Responsible Use

AGROVANTA is an experimental academic research prototype.

- Image classification results depend on the quality and distribution of training data.
- High performance on PlantVillage does not establish equivalent accuracy in real agricultural environments.
- Model predictions are not expert-confirmed diagnoses.
- Agricultural recommendations require reliable and relevant supporting information.
- Language support will be limited to languages that have been implemented and evaluated.
- The system is not a substitute for agricultural experts, KVK specialists, or official agricultural advisories.

## 15. Project Information

**Project:** AGROVANTA  
**Title:** Farmer Advisory Chatbot Using Multilingual NLP  
**Internship Programme:** IIIT Allahabad – DeLTA 2026  
**Domain:** Artificial Intelligence, Machine Learning, Deep Learning, Natural Language Processing, and Agricultural Technology  
**Developer:** Dipanjana Ghosh  
**Institution:** VIT-AP University, Department of Computer Science and Engineering  
**Repository:** [Dipan2208/AGROVANTA](https://github.com/Dipan2208/AGROVANTA)

---

*AGROVANTA aims to explore how multilingual language understanding, plant image analysis, and reliable agricultural knowledge retrieval can work together to make digital agricultural assistance more accessible and context-aware.*
