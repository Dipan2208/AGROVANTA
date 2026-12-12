# AGROVANTA
## Research Proposal

### Farmer Advisory Chatbot Using Multilingual NLP

**Researcher:** Dipanjana Ghosh  
**Department:** Computer Science and Engineering  
**Institution:** VIT-AP University, Amaravati, Andhra Pradesh, India  
**Internship Programme:** IIIT Allahabad – Winter Internship & Project Certificate Programme on Deep Learning Technology and Applications (DeLTA 2026)  
**Research Domain:** Artificial Intelligence, Deep Learning, Multilingual Natural Language Processing, and Agricultural Technology

---

## 1. Abstract

Agriculture remains a major source of livelihood in India, yet farmers often face difficulties accessing reliable and timely agricultural information because of language barriers, limited access to domain experts, and the complexity of crop-related problems. Existing digital advisory systems may rely primarily on textual queries or image-based classification, which can limit their ability to understand agricultural problems in their full context.

This research proposes AGROVANTA, a web-based agricultural assistance system integrating multilingual Natural Language Processing (NLP) with deep learning-based plant image analysis. The proposed system will process textual queries through language identification, text normalisation, intent classification, and agricultural entity extraction. In parallel, uploaded plant images will be analysed using a deep learning classification model to identify potential disease categories.

The information obtained from both modalities will be integrated to retrieve relevant guidance from a curated agricultural knowledge base. The system will generate context-aware responses in the selected language, supported by relevant information sources. An uncertainty-handling mechanism will also be explored to reduce the possibility of presenting unreliable predictions as confirmed diagnoses.

The initial implementation will focus on a limited language and agricultural category scope, allowing the system to be developed and evaluated systematically.

**Keywords:** Agricultural Advisory, Multilingual NLP, Deep Learning, Plant Disease Classification, MobileNetV2, Image Analysis, Knowledge Retrieval, Multimodal AI.

---

## 2. Introduction

Agriculture is an important sector of the Indian economy and supports the livelihood of a significant proportion of the population. Farmers require access to timely information regarding crop diseases, pest management, cultivation practices, soil conditions, and crop management.

However, accessing such information can be challenging due to differences in regional languages, limited digital literacy, geographical constraints, and the availability of agricultural experts.

Recent developments in Artificial Intelligence have created opportunities to improve agricultural advisory systems. Natural Language Processing enables systems to understand user queries, while deep learning-based computer vision can identify visual patterns associated with plant diseases.

Despite these advancements, text-based advisory systems may not adequately interpret visual crop symptoms, and image classification systems may not consider the textual description or context provided by the farmer.

AGROVANTA proposes an integrated approach in which textual and visual information are processed together to support more context-aware agricultural information retrieval.

---

## 3. Problem Statement

Farmers may encounter agricultural problems that require both textual understanding and visual interpretation.

For example, a farmer experiencing leaf discoloration may describe the symptoms in a regional language and provide an image of the affected plant. A text-only system may not adequately interpret the visual symptoms, while an image-only classifier may not consider the farmer's description, crop conditions, or additional context.

There is therefore a need to investigate an agricultural advisory system that can:

1. Understand agricultural queries expressed in selected Indian languages.
2. Extract relevant crop names, disease references, and symptoms.
3. Analyse uploaded plant images using deep learning.
4. Integrate textual and visual information.
5. Retrieve relevant agricultural guidance from reliable sources.
6. Communicate uncertainty instead of presenting every prediction as a confirmed result.

AGROVANTA addresses this problem through a proposed multilingual and image-assisted agricultural advisory framework.

---

## 4. Research Objectives

The primary objective is to develop and evaluate an integrated agricultural advisory prototype combining multilingual NLP, plant image classification, and agricultural knowledge retrieval.

The specific objectives are:

1. Implement language identification and text normalisation for agricultural queries.
2. Develop an intent classification and agricultural entity extraction pipeline.
3. Implement a deep learning-based plant disease image classification model.
4. Investigate the integration of textual symptoms and visual predictions.
5. Develop a curated agricultural knowledge base using reliable reference sources.
6. Retrieve relevant agricultural information based on the processed query context.
7. Generate understandable responses in the selected language.
8. Explore uncertainty handling for unclear queries and unreliable predictions.
9. Evaluate the individual components and the integrated system.

---

## 5. Proposed Methodology

The proposed methodology is divided into five major stages.

### 5.1 Multilingual Text Processing

The textual processing component will analyse agricultural queries provided by users.

The proposed processing pipeline includes:

- Language identification.
- Text normalisation.
- Intent classification.
- Agricultural entity extraction.
- Identification of crop names, disease references, and symptoms.

The initial language scope will include English and Hindi, with an additional Indian language considered depending on implementation feasibility.

### 5.2 Plant Image Analysis

The image analysis component will process uploaded photographs of affected plants or leaves.

A deep learning-based image classification model will be used to predict potential plant disease categories.

The current image classification implementation uses MobileNetV2 with transfer learning and fine-tuning.

The primary dataset is PlantVillage. PlantDoc is considered for additional evaluation under more varied image conditions.

The classification output will be treated as a model prediction rather than a confirmed agricultural diagnosis.

### 5.3 Text–Image Context Integration

The proposed integration component will combine information extracted from textual queries with predictions obtained from plant images.

For example, when a farmer uploads an image of a tomato leaf and describes visible symptoms, the system will use both sources of information to construct a more informative retrieval query.

This component will investigate whether combined textual and visual context improves the relevance of retrieved agricultural information compared with using either input independently.

### 5.4 Agricultural Knowledge Retrieval

A curated agricultural knowledge base will be developed using relevant information from reliable sources.

Potential sources include:

- Indian Council of Agricultural Research (ICAR).
- Krishi Vigyan Kendras (KVKs).
- Agricultural universities.
- Government agricultural publications.
- Relevant research publications.

The retrieval component will identify information relevant to the processed query and provide supporting references where available.

### 5.5 Response Generation and Uncertainty Handling

The final response component will use the retrieved agricultural information and processed context to generate understandable guidance.

The proposed system will:

- Generate responses in the selected language.
- Use retrieved information as supporting context.
- Request additional information when queries are unclear.
- Handle low-confidence image predictions carefully.
- Avoid presenting uncertain model outputs as confirmed diagnoses.

---

## 6. System Architecture

The proposed architecture follows the workflow below:

```text
                  FARMER
                    |
             WEB INTERFACE
                    |
          TEXT QUERY / IMAGE UPLOAD
                    |
              INPUT PROCESSING
                    |
          +---------+---------+
          |                   |
    TEXT PROCESSING      IMAGE ANALYSIS
          |                   |
    Language Detection   Image Validation
    Text Normalisation    Preprocessing
    Intent Classification Disease Classification
    Entity Extraction     Prediction Scores
          |                   |
          +---------+---------+
                    |
           CONTEXT INTEGRATION
                    |
        AGRICULTURAL KNOWLEDGE RETRIEVAL
                    |
          CONTEXT-AWARE RESPONSE
                    |
          MULTILINGUAL OUTPUT
                    |
             FARMER ADVISORY
```

---

## 7. Dataset Description

### 7.1 PlantVillage Dataset

PlantVillage is the primary dataset for the current plant disease classification component.

The commonly reported dataset contains approximately 54,306 images across 38 categories, including healthy and diseased plant classes.

The current locally processed dataset manifest contains 54,305 images distributed across 38 classes.

It will be used for model training, validation, and held-out testing.

### 7.2 PlantDoc Dataset

PlantDoc is considered as an additional dataset for examining classification performance under more varied and field-like image conditions.

Its use will help investigate the limitations of models trained primarily on controlled image datasets.

### 7.3 Agricultural Question-Answering Resources

Relevant multilingual agricultural question-answering resources and research datasets will be examined to guide the development of the NLP and advisory components.

### 7.4 Curated Agricultural Documents

Agricultural publications from ICAR, KVKs, agricultural universities, and other reliable sources will be considered for building the knowledge base.

Dataset availability, licensing, language coverage, and consistency will be examined before use.

---

## 8. Current Image Classification Implementation

The current image classification component uses MobileNetV2 through transfer learning and fine-tuning.

**Model details**

| Parameter | Value |
|---|---|
| Architecture | MobileNetV2 |
| Framework | TensorFlow / Keras |
| Input dimensions | 160 × 160 × 3 |
| Output categories | 38 |
| Dataset | PlantVillage |
| Training strategy | Transfer learning and fine-tuning |

### 8.1 Held-Out Test Results

The current fine-tuned model achieved the following results on the held-out PlantVillage test split:

| Metric | Result |
|---|---:|
| Accuracy | 97.37% |
| Macro Precision | 96.09% |
| Macro Recall | 97.12% |
| Macro F1-score | 96.52% |
| Weighted F1-score | 97.38% |

These results indicate the model's performance on the current held-out dataset split. They do not establish equivalent performance on field photographs or across different environmental conditions.

### 8.2 Model Inspection

Grad-CAM-based qualitative inspection has also been explored to examine image regions contributing to selected model predictions.

This analysis is intended as an interpretability aid and does not independently establish that the model has learned reliable disease-specific visual features.

---

## 9. Evaluation Strategy

The evaluation will consider both individual components and the complete integrated system.

| Component | Evaluation Measures |
|---|---|
| Language identification | Accuracy |
| Intent classification | Macro-F1 |
| Entity extraction | Precision, Recall, F1 |
| Image classification | Accuracy, Precision, Recall, F1 |
| Knowledge retrieval | Relevance and source consistency |
| Response generation | Relevance and language consistency |
| Integrated system | Comparative response relevance |
| Uncertainty handling | Behaviour on unclear or low-confidence inputs |

### Comparative Evaluation

Three input configurations are proposed:

1. **Text-only:** Agricultural guidance retrieved using the textual query.
2. **Image-only:** Agricultural information retrieved using the image classification output.
3. **Combined-input:** Agricultural information retrieved using both textual and visual context.

The comparison will help investigate the contribution of multimodal context to agricultural information retrieval.

---

## 10. Expected Outcomes

The expected outcomes of the research include:

1. A functional prototype for agricultural question answering.
2. A multilingual agricultural query processing component.
3. A deep learning-based plant disease classification component.
4. A framework for integrating textual and visual information.
5. A curated agricultural knowledge retrieval mechanism.
6. Context-aware responses with supporting information sources.
7. An evaluation of text-only, image-only, and combined-input approaches.
8. An analysis of system limitations and uncertainty-handling behaviour.

---

## 11. Research Contribution

The primary research direction of AGROVANTA is the integration of multilingual agricultural query understanding with image-based plant disease predictions and knowledge-grounded information retrieval.

Rather than treating text-based advisory and image classification as independent functions, the proposed framework investigates how their outputs can be combined to improve the contextual relevance of retrieved agricultural guidance.

The research will also examine language