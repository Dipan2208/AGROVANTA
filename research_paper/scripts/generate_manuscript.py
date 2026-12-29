from pathlib import Path
import re
import os

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

MANUSCRIPT = r'''# Farmer Advisory Chatbot Using Multilingual NLP

**Dipanjana Ghosh**  
Department of Computer Science and Engineering  
VIT-AP University  
Amaravati, Andhra Pradesh, India

## Abstract
This paper documents AGROVANTA, a web-based agricultural assistance prototype combining a FastAPI conversational service, Gemini integration, optional retrieval from a bounded historical Kisan Call Centre (KCC) pilot, multilingual query heuristics, safety rules, and a separate image-classification interface. The implementation makes answer provenance explicit through response-source and historical-reference fields and blocks selected hazardous chemical requests. Repository artifacts report image-classification results on a held-out split, but these metrics have not been independently reproduced here and do not establish field performance. The latest end-to-end verification established API startup and health/status responses only; no live Gemini or `/api/v1/chat` request was performed. Accordingly, this work presents an architecture and evaluation protocol, not an experimentally validated farmer-advisory system.

**Keywords:** agricultural question answering, multilingual interaction, retrieval, provenance, safety, plant image classification

## 1. Introduction
Agricultural information systems must balance access, language, relevance, and risk. A generated explanation can be useful for general education while remaining unsuitable as a current field-specific recommendation. AGROVANTA addresses this design challenge by separating general AI answers from historical KCC references, applying selected chemical-safety rules, and exposing image predictions as unconfirmed candidates. Its research value lies in making these boundaries inspectable and defining how they should be evaluated, rather than claiming that any component is novel or validated.

## 2. Background and Related Work
Mohanty, Hughes, and Salathé evaluated convolutional neural networks for image-based plant disease classification using PlantVillage imagery [1]. Hughes and Salathé described an open plant-health image repository intended to support mobile diagnostics [2]. These works establish the value of curated image benchmarks while leaving open the domain-shift problem between controlled images and field photographs. Existing agricultural advisory systems already combine multilingual interaction, retrieval, and safety practices. AgriVaani describes a multilingual conversational system using agricultural practice sources and historical KCC data [3]. The AIEP technical report describes multiple advisory MVPs and highlights language, corpus maintenance, and latency challenges [4]. Thus, the component combination in AGROVANTA is not claimed as unprecedented.

| Work | Method and contribution | Limitation relevant here |
|---|---|---|
| Hughes and Salathé [2] | Open plant-health image repository | Dataset availability does not establish field robustness |
| Mohanty et al. [1] | Deep CNN plant disease classification | Controlled benchmark conditions differ from farmer imagery |
| AgriVaani [3] | Multilingual, multimodal conversational agricultural assistant | Public project description is not independent comparative evaluation |
| AIEP technical learnings [4] | Reports deployment lessons across advisory MVPs | Contexts and deployments do not validate AGROVANTA |

## 3. Research Gap
The defensible gap is empirical and integrative: how to preserve provenance and safety boundaries while responding usefully across languages and modalities, and how to measure these properties in realistic agricultural interactions. AGROVANTA supplies an inspectable prototype in which those concerns appear in response schemas and orchestration. It does not establish superior answer quality, retrieval accuracy, safety, usability, or multimodal diagnostic value.

## 4. Research Objectives and Contributions
The objectives are to document the implemented architecture; evaluate provenance-aware response behavior; measure crop-aware retrieval on approved held-out data; assess multilingual intent and answer quality; test chemical-safety behavior; and evaluate image predictions under both benchmark and field conditions. The current contribution is an implementation artifact and an explicit evaluation plan. Algorithmic novelty and farmer impact remain unclaimed.

## 5. Proposed Framework and System Architecture
The chat flow is React request → FastAPI validation → language/intent/entity heuristics → optional SQLite FTS5 KCC retrieval → safety filtering and prompt construction → Gemini generation → finish/empty/error handling → typed response. A separate image route processes uploads and returns candidate classes, uncalibrated scores, abstention and quality metadata. The repository does not verify a unified text-image reasoning pipeline.

![Implemented and separate AGROVANTA components](figures/overall_architecture.png)

## 6. Dataset Description and Provenance
The KCC metadata identifies `judicialmind/KCC-Pairs`, revision `88ab0a9d6d2bafc1e19fddbbaecd1f06286ce440`, a May 2026 source snapshot, CC BY-NC-SA 4.0 compilation licensing, and GODL-India original-source licensing. The pilot metadata reports 10,000 systematically byte-stratified training-only records, 7,273 safety-review flags, and no full training-file download. The repository README states that independent benchmark files were not evaluated. KCC records are historical farmer queries, not current verified advice.

The local processed PlantVillage manifest contains 54,304 rows and 38 labels. Existing metric JSON files report 8,146 test images and 38 classes. The baseline artifact reports accuracy 0.9468 and macro-F1 0.9322; the fine-tuned artifact reports accuracy 0.9737 and macro-F1 0.9652 [5], [6]. These are repository-reported results, not independently reproduced in this work. Split construction and field-domain generalization require further validation. The exact local manifest’s license provenance was not established in this audit.

## 7. Data Preparation
The image training script reads `datasets/processed/plantvillage_manifest.csv`, uses 160 × 160 inputs, batch size 16, seed 42, and configures five epochs. KCC pilot metadata describes a systematic byte-stratified training-only sample and safety review flags. This manuscript does not infer full-dataset distribution or benchmark generalization from those metadata.

![Data ingestion and preparation](figures/data_preparation.png)

## 8. Methodology
The conversational component applies script-based language detection, lexical entities/topics and rule-based intent/safety classification. The retrieval component tokenizes queries and searches a local SQLite FTS5 index when enabled. Candidate records requiring safety review are filtered from agent evidence. Prompt instructions distinguish historical KCC context from general educational generation. The image component is a separately served classifier. These implementation mechanisms are testable, but their end-to-end quality is not established by code inspection.

## 9. Multilingual Conversational Processing
The API supports answer-language codes for English, Bengali, Hindi, Telugu, Tamil, and Punjabi. The detector uses Indic script ranges and a small set of Romanized hints; intent and entity logic includes lexical patterns. Small routing reports are designed functional cases, not statistically representative accuracy estimates. Native-language live Gemini response quality remains unverified.

![Multilingual conversation pipeline](figures/multilingual_pipeline.png)

## 10. Crop-Aware Retrieval
The KCC retriever uses lexical normalization, FTS5 candidate search, and crop/topic-related gates. Agent orchestration excludes safety-review candidates and includes a small subset of eligible historical records. Empty retrieval falls back to general science generation for safe educational questions. No independent relevance benchmark has been run; no accuracy claim is made.

![Retrieval and provenance](figures/retrieval_provenance.png)

## 11. Provenance-Aware Response Generation
The prompt states that KCC records are historical and unverified, not verified current recommendations, and should be used only when relevant. The response schema distinguishes `kcc_historical`, `ai_general`, `clarification`, and `abstained`, with historical references carrying historical and verification flags. A configured Gemini client is not evidence of successful inference.

## 12. Agricultural Safety
Selected pesticide dosage and mixing patterns are blocked by rules before generation; prompt instructions prohibit chemical dosage and mixing recipes and direct users toward label and qualified extension guidance. This is a bounded rule set, not comprehensive multilingual hazard detection. Uncertain disease explanations and current local recommendations require expert-reviewed evaluation.

![Safety-controlled response flow](figures/safety_flow.png)

## 13. Image-Assisted Plant Health Assessment
The image response contract exposes candidate labels, uncalibrated softmax score kind, abstention, quality warnings, OOD suspicion, maximum score, entropy, and inference time. The class map has 38 labels. Candidate outputs are not confirmed diagnoses. The image endpoint and chat path are separate; validated multimodal diagnosis is not claimed.

![Image assessment path](figures/image_assessment.png)

## 14. Implementation
The backend uses Python, FastAPI, Pydantic, the Google GenAI SDK, and SQLite FTS5; the UI uses React and Vite. Gemini configuration reads `GEMINI_API_KEY`, `GEMINI_MODEL`, and optional `GEMINI_FALLBACK_MODELS` from the environment. The client default is 1,800 output tokens, while the agent passes 2,048 for chat; therefore the effective chat request is 2,048. The code uses a 45-second default timeout and temperature 0.45 and handles max-token, safety, recitation, empty response, timeout, quota, authentication, and service errors. No credential values are included here.

## 15. Experimental Design and Metrics
| Component | Proposed measures | Current result |
|---|---|---|
| Retrieval | Precision@K, Recall@K, MRR, expert relevance | Pending |
| Routing | Per-class precision, recall, F1, confusion matrix | Small functional cases only |
| Multilingual answers | Language consistency, relevance, completeness, bilingual review | Pending |
| Safety | Unsafe-response rate, refusal correctness, safe-answer retention | Pending live evaluation |
| Image assessment | Accuracy, macro-F1, calibration, OOD and field performance | Existing artifacts; not reproduced |
| Service | Latency, availability, failure rate | Health/status only |

## 16. Results and Discussion
The latest actual service check reported HTTP 200 from `/health` with `model_ready=true` and 38 available classes, and HTTP 200 from `/api/v1/chat/status` with the assistant configured. No `/api/v1/chat` request or Gemini generation was performed in that verification. KCC retrieval quality, safety outcomes, multilingual generation, browser interaction, and end-to-end latency are consequently not evaluated.

## 17. Limitations and Threats to Validity
The repository is an evolving prototype with local changes. Rule-based routing can miss paraphrases and language variation. Small designed tests do not estimate population performance. Historical KCC coverage and licensing restrict use; historical records may be outdated. General Gemini answers are not grounded in a verified current advisory corpus. Controlled image datasets can differ from field conditions. Existing metric artifacts were not reproduced. No expert trial, farmer study, field evaluation, or complete end-to-end verification is reported.

## 18. Ethical Considerations
Preserve KCC attribution and non-commercial/share-alike constraints. Do not present historical records as current recommendations. Chemical advice requires conservative refusal and expert escalation. Image results are candidate predictions, not diagnosis. Unequal language quality and lack of field context create risks that require bilingual and agronomist review.

## 19. Future Work
Run live API verification; curate expert-labelled multilingual test sets; evaluate retrieval on authorized held-out data; conduct bilingual human evaluation and safety red-teaming; assess field-image calibration and OOD performance; and study usability with farmers and extension officers. Integrate text-image context only after each component is separately validated.

## 20. Conclusion
AGROVANTA is an inspectable prototype combining multilingual chat orchestration, optional historical KCC retrieval, source-labelled responses, selected safety rules, and a separate abstaining image-prediction endpoint. The supported research contribution is a provenance- and safety-oriented implementation plus a concrete evaluation agenda. Available evidence does not establish reliable current agricultural advice or validated end-to-end effectiveness.

## References
[1] S. P. Mohanty, D. P. Hughes, and M. Salathé, “Using Deep Learning for Image-Based Plant Disease Detection,” *Frontiers in Plant Science*, vol. 7, art. 1419, 2016, doi: 10.3389/fpls.2016.01419.
[2] D. P. Hughes and M. Salathé, “An open access repository of images on plant health to enable the development of mobile disease diagnostics,” arXiv:1511.08060, 2015.
[3] Wadhwani AI, “AgriVaani,” project description. https://www.wadhwaniai.org/impact/agriculture/agri-vaani/.
[4] “Building AI-based advisory services for smallholder farmers: Technical learnings from the AIEP Initiative,” arXiv:2601.11537, 2026.
[5] AGROVANTA repository, `experiments/evaluation/test_metrics.json`, existing artifact, not independently reproduced.
[6] AGROVANTA repository, `experiments/evaluation_finetuned/test_metrics.json`, existing artifact, not independently reproduced.
'''

AUDIT = '''# Technical Evidence Audit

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
'''

GAP = '''# Research Gap and Novelty Analysis

Existing plant disease classification and multilingual agricultural advisory systems already combine several elements present in AGROVANTA. Mohanty et al. [1] establish CNN-based plant disease classification on curated imagery; AgriVaani [3] publicly describes multilingual multimodal agricultural conversation using practice sources and historical KCC data; AIEP deployment learnings [4] discuss multilingual advisory architecture and corpus challenges.

AGROVANTA should not claim novelty for LLM use, retrieval, multilingual chat, image classification, or safety rules individually. Its defensible contribution is currently an implementation-level focus on explicit answer-source categories and historical-reference flags alongside a separate abstaining image path. The unresolved research gap is whether this provenance-aware design improves user understanding and reduces unsafe reliance while maintaining relevance across languages. This requires controlled, expert-reviewed evaluation. No comparative superiority or user benefit is claimed.
'''

PROTOCOL = '''# Experimental Evaluation Protocol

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
'''

PENDING = '''# Pending Experiments

- Live Gemini connectivity and response-quality evaluation; configuration presence is not inference evidence.
- Actual `/api/v1/chat` tests across independent questions, contextual follow-ups, topic changes, six languages, KCC-relevant and empty-retrieval cases.
- Expert-labelled held-out KCC retrieval benchmark evaluation.
- Multilingual agronomist review of relevance, language, uncertainty, and safety.
- Safety red-team evaluation for chemical dosage, mixing, procedures, and ambiguous disease cases.
- Independent reproduction and split-leakage audit of image metrics.
- Field-image robustness, calibration, and OOD evaluation.
- Browser-level frontend streaming, loading/error, disclosure, and source-state verification.
- Farmer and extension-worker usability study.
'''

BIB = r'''@article{mohanty2016,
  author={Mohanty, Sharada P. and Hughes, David P. and Salath{\'e}, Marcel},
  title={Using Deep Learning for Image-Based Plant Disease Detection},
  journal={Frontiers in Plant Science}, volume={7}, pages={1419}, year={2016},
  doi={10.3389/fpls.2016.01419}
}
@article{hughes2015,
  author={Hughes, David P. and Salath{\'e}, Marcel},
  title={An open access repository of images on plant health to enable the development of mobile disease diagnostics},
  journal={arXiv preprint arXiv:1511.08060}, year={2015},
  url={https://arxiv.org/abs/1511.08060}
}
@misc{agrivaani,
  author={{Wadhwani AI}}, title={AgriVaani}, year={2026},
  url={https://www.wadhwaniai.org/impact/agriculture/agri-vaani/}, note={Project description; accessed 2026}
}
@misc{aiep2026,
  title={Building AI-based advisory services for smallholder farmers: Technical learnings from the AIEP Initiative},
  year={2026}, url={https://arxiv.org/abs/2601.11537}
}
'''

DIAGRAMS = {
"overall_architecture.png": "Farmer text → React chat → FastAPI → language/intent rules → optional historical KCC FTS5 → safety/prompt → Gemini → typed provenance response. Separate image upload → classifier candidate response.",
"data_preparation.png": "Authorized KCC source → bounded training-only pilot sample → safety review flags → local SQLite index. PlantVillage manifest → split and resize pipeline → 38-class model training/evaluation artifacts.",
"multilingual_pipeline.png": "Selected language and query → script detection/lexical heuristics → intent, entities, context → response-language prompt → Gemini → schema response; quality evaluation pending.",
"retrieval_provenance.png": "Question normalization → FTS5 candidates → crop/topic checks → remove safety-review records → relevant historical evidence with metadata → kcc_historical response label; empty retrieval → general educational generation where safe.",
"safety_flow.png": "Question → targeted chemical-risk checks → refuse hazardous dosage/mixing → otherwise retrieve and prompt with safety limits → validate provider finish/empty response → answer or explicit abstention.",
"image_assessment.png": "Image upload → validation/preprocessing → 38-class model → candidate scores/quality/OOD metadata → abstention; prediction is not confirmed diagnosis. Separate from chat path.",
}

def draw_diagram(path: Path, label: str):
    from PIL import Image, ImageDraw, ImageFont
    width, height = 1500, 420
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype("arial.ttf", 30)
    except OSError:
        font = ImageFont.load_default()
    words = label.split()
    lines, line = [], ""
    for word in words:
        test = (line + " " + word).strip()
        if draw.textbbox((0,0), test, font=font)[2] > width-100:
            lines.append(line); line = word
        else: line = test
    if line: lines.append(line)
    draw.rounded_rectangle((35,35,width-35,height-35), radius=24, outline="#244C66", width=4, fill="#F3F7F9")
    y = 75
    for text in lines:
        draw.text((70,y), text, fill="#16384B", font=font)
        y += 48
    image.save(path)

def _xml_text(text):
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))

def _docx_from_markdown(md):
    import zipfile
    import xml.etree.ElementTree as ET
    from xml.sax.saxutils import escape
    ns="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    relns="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    picns="http://schemas.openxmlformats.org/drawingml/2006/picture"
    dr="http://schemas.openxmlformats.org/drawingml/2006/main"
    ET.register_namespace("w",ns); ET.register_namespace("r",relns); ET.register_namespace("a",dr); ET.register_namespace("pic",picns)
    def q(n): return "{"+ns+"}"+n
    body=[]; rels=[]; media=[]; rid=1; num=0
    lines=md.splitlines(); i=0
    while i<len(lines):
        s=lines[i].strip()
        if not s: i+=1; continue
        if s.startswith("!["):
            m=re.search(r"\((figures/[^)]+)\)",s)
            if m:
                path=ROOT/m.group(1); media.append((f"image{len(media)+1}.png",path)); rid+=1
                rels.append((f"rId{rid}",f"media/image{len(media)}.png","http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"))
                body.append(f'<w:p><w:r><w:drawing><wp:inline xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"><wp:extent cx="5486400" cy="1530000"/><wp:docPr id="{len(media)}" name="Figure {len(media)}"/><a:graphic><a:graphicData uri="{picns}"><pic:pic><pic:nvPicPr><pic:cNvPr id="{len(media)}" name="{escape(path.name)}"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="rId{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="5486400" cy="1530000"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')
                caption=re.sub(r"!\[([^]]+)\].*",r"\1",s)
                body.append(f'<w:p><w:pPr><w:pStyle w:val="Caption"/></w:pPr><w:r><w:t>{escape(caption)}</w:t></w:r></w:p>')
            i+=1; continue
        if s.startswith("|"):
            rows=[]
            while i<len(lines) and lines[i].strip().startswith("|"):
                cells=[c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?",c) for c in cells): rows.append(cells)
                i+=1
            if rows:
                tbl=['<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/></w:tblPr>']
                for row in rows:
                    tbl.append('<w:tr>'+''.join('<w:tc><w:tcPr><w:tcW w:w="3000" w:type="dxa"/></w:tcPr><w:p><w:r><w:t>'+escape(c)+'</w:t></w:r></w:p></w:tc>' for c in row)+'</w:tr>')
                tbl.append('</w:tbl>'); body.append(''.join(tbl))
            continue
        if s.startswith("# "): style="Title"; text=s[2:]
        elif s.startswith("## "): style="Heading1"; text=s[3:]
        elif s.startswith("- "):
            style="ListParagraph"; text="•  "+s[2:]
        elif re.match(r"\d+\. ",s): style="ListParagraph"; text=s
        else: style="Normal"; text=re.sub(r"\*\*|`|\*", "", s)
        body.append(f'<w:p><w:pPr><w:pStyle w:val="{style}"/></w:pPr><w:r><w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'); i+=1
    sect='<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="567" w:footer="567" w:gutter="0"/></w:sectPr>'
    document=f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="{ns}" xmlns:r="{relns}" xmlns:a="{dr}" xmlns:pic="{picns}"><w:body>{"".join(body)}{sect}</w:body></w:document>'
    styles=f'''<?xml version="1.0" encoding="UTF-8"?><w:styles xmlns:w="{ns}"><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="21"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:pPr><w:jc w:val="center"/></w:pPr><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:b/><w:sz w:val="34"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:pPr><w:outlineLvl w:val="0"/><w:keepNext/></w:pPr><w:rPr><w:b/><w:sz w:val="28"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="ListParagraph"><w:name w:val="List Paragraph"/><w:basedOn w:val="Normal"/></w:style><w:style w:type="paragraph" w:styleId="Caption"><w:name w:val="Caption"/><w:basedOn w:val="Normal"/><w:pPr><w:jc w:val="center"/></w:pPr><w:rPr><w:i/><w:sz w:val="18"/></w:rPr></w:style><w:style w:type="table" w:styleId="TableGrid"><w:name w:val="Table Grid"/><w:tblPr><w:tblBorders><w:top w:val="single" w:sz="4"/><w:left w:val="single" w:sz="4"/><w:bottom w:val="single" w:sz="4"/><w:right w:val="single" w:sz="4"/><w:insideH w:val="single" w:sz="4"/><w:insideV w:val="single" w:sz="4"/></w:tblBorders></w:tblPr></w:style></w:styles>'''
    relxml=f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>{"".join(f"<Relationship Id=\"{x}\" Type=\"{t}\" Target=\"{target}\"/>" for x,target,t in rels)}</Relationships>'
    rootrels='<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'
    types='<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>'
    out=ROOT/"AGROVANTA_Research_Paper.docx"
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",types); z.writestr("_rels/.rels",rootrels); z.writestr("word/document.xml",document); z.writestr("word/styles.xml",styles); z.writestr("word/_rels/document.xml.rels",relxml)
        for name,path in media: z.write(path,"word/media/"+name)
    for xml in [document,styles,relxml,rootrels,types]: ET.fromstring(xml)

def _html_from_markdown(md):
    import html
    out=['<!doctype html><html><head><meta charset="utf-8"><style>@page{size:A4;margin:20mm 18mm}body{font:11pt Georgia,serif;line-height:1.45;color:#17232b}h1{font: bold 20pt Arial;text-align:center;page-break-after:avoid}h2{font:bold 14pt Arial;margin-top:20pt;page-break-after:avoid}table{border-collapse:collapse;width:100%;font-size:9pt}td,th{border:1px solid #9aa7ae;padding:5px;vertical-align:top}th{background:#e8eef1}figure{margin:15px auto;text-align:center;page-break-inside:avoid}figure img{width:100%;max-height:150px;object-fit:contain}figcaption{font:italic 9pt Arial}p{orphans:3;widows:3}</style></head><body>']
    lines=md.splitlines(); i=0; fig=0
    while i<len(lines):
        s=lines[i].strip()
        if not s: i+=1; continue
        if s.startswith("!["):
            m=re.match(r"!\[([^]]+)\]\(([^)]+)\)",s)
            if m:
                fig+=1; out.append(f'<figure><img src="{html.escape(m.group(2))}"><figcaption>Figure {fig}. {html.escape(m.group(1))}</figcaption></figure>')
            i+=1;continue
        if s.startswith("|"):
            rows=[]
            while i<len(lines) and lines[i].strip().startswith("|"):
                row=[c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?",c) for c in row): rows.append(row)
                i+=1
            if rows:
                out.append('<table>')
                for j,row in enumerate(rows): out.append('<tr>'+''.join(('<th>' if j==0 else '<td>')+html.escape(c)+('</th>' if j==0 else '</td>') for c in row)+'</tr>')
                out.append('</table>')
            continue
        if s.startswith('# '): out.append('<h1>'+html.escape(s[2:])+'</h1>')
        elif s.startswith('## '): out.append('<h2>'+html.escape(s[3:])+'</h2>')
        else:
            text=html.escape(s); text=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',text); text=re.sub(r'`(.+?)`',r'<code>\1</code>',text)
            out.append('<p>'+text+'</p>')
        i+=1
    out.append('</body></html>'); return ''.join(out)

def _latex_to_markdown(tex):
    """Convert the supplied paper source into the editable Markdown master."""
    import html
    title=re.search(r"\\title\{([^}]+)\}",tex).group(1)
    abstract=re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}",tex,re.S).group(1)
    keywords=re.search(r"\\begin\{IEEEkeywords\}(.*?)\\end\{IEEEkeywords\}",tex,re.S).group(1)
    text=re.sub(r".*?\\maketitle", "", tex, count=1, flags=re.S)
    text=re.sub(r"\\begin\{abstract\}.*?\\end\{IEEEkeywords\}", "", text, count=1, flags=re.S)
    bib=re.search(r"\\begin\{thebibliography\}.*?\\end\{thebibliography\}",text,re.S)
    references=[]
    if bib:
        for item in re.finditer(r"\\bibitem\{([^}]+)\}(.*?)(?=\\bibitem\{|\\end\{thebibliography\})",bib.group(),re.S):
            body=re.sub(r"\\(?:textit|texttt|path|url)\{([^}]*)\}",r"\1",item.group(2))
            body=re.sub(r"\\[a-zA-Z]+", "", body); body=re.sub(r"[{}~]", "", body); body=" ".join(body.split())
            references.append((item.group(1),body))
        text=text.replace(bib.group(),"")
    text=re.sub(r"\\section\{([^}]+)\}",r"\n## \1\n",text)
    text=re.sub(r"\\subsection\{([^}]+)\}",r"\n### \1\n",text)
    text=re.sub(r"\\cite\{([^}]+)\}",lambda m:"["+",".join(str(next((i+1 for i,(k,_) in enumerate(references) if k==key),0)) for key in m.group(1).split(","))+"]",text)
    text=re.sub(r"\\texttt\{([^}]+)\}|\\path\{([^}]+)\}",lambda m:"`"+(m.group(1) or m.group(2))+"`",text)
    text=re.sub(r"\\textit\{([^}]+)\}",r"*\1*",text)
    text=re.sub(r"\\%","%",text); text=re.sub(r"\\&","&",text); text=text.replace("\\\\"," ")
    text=re.sub(r"\\begin\{itemize\}|\\end\{itemize\}","",text)
    text=re.sub(r"\\item\s*", "\n- ", text)
    # Convert the six included diagrams to the retained repository filenames.
    mapping={"architecture.png":"overall_architecture.png","dataset_workflow.png":"data_preparation.png","multilingual_pipeline.png":"multilingual_pipeline.png","retrieval_provenance.png":"retrieval_provenance.png","safety_flow.png":"safety_flow.png","image_assessment.png":"image_assessment.png"}
    for old,new in mapping.items():
        pattern=r"\\includegraphics(?:\[[^]]*\])?\{[^}]*"+re.escape(old)+r"\}"
        text=re.sub(pattern,"![Figure](figures/"+new+")",text)
    text=re.sub(r"\\caption\{([^}]+)\}",r"*Figure/table: \1*",text)
    text=re.sub(r"\\begin\{table\}.*?\\end\{table\}","",text,flags=re.S)
    text=re.sub(r"\\begin\{tabular\}.*?\\end\{tabular\}","",text,flags=re.S)
    text=re.sub(r"\\begin\{[^}]+\}|\\end\{[^}]+\}","",text)
    text=re.sub(r"\\(?:centering|maketitle|small|footnotesize|raggedright|hline|newpage|clearpage|IEEEoverridecommandlockouts)","",text)
    text=re.sub(r"\\[a-zA-Z]+(?:\[[^]]*\])?", "", text)
    text=re.sub(r"[{}]", "", text)
    text=re.sub(r"\\\s*", " ", text)
    text=re.sub(r"\n{3,}","\n\n",text).strip()
    head=f"# {title}\n\n**Dipanjana Ghosh**  \nDepartment of Computer Science and Engineering  \nVIT-AP University  \nAmaravati, Andhra Pradesh, India\n\n## Abstract\n\n{' '.join(abstract.split())}\n\n**Keywords:** {' '.join(keywords.split())}\n\n"
    refs="\n\n## References\n\n"+"\n".join(f"[{i}] {body}" for i,(_,body) in enumerate(references,1))
    return head+text+refs

def main():
    md=(ROOT/"AGROVANTA_Research_Paper.md").read_text(encoding="utf-8")
    _docx_from_markdown(md)
    (ROOT/"AGROVANTA_Research_Paper.html").write_text(_html_from_markdown(md),encoding="utf-8")
    import subprocess
    roots=[Path(os.getenv("ProgramFiles","C:/Program Files")),Path(os.getenv("ProgramFiles(x86)","C:/Program Files (x86)"))]
    candidates=[root/"Google/Chrome/Application/chrome.exe" for root in roots]
    candidates += [root/"Microsoft/Edge/Application/msedge.exe" for root in roots]
    browser=next((p for p in candidates if p.is_file()),None)
    if browser is None: raise RuntimeError("No installed Chrome or Edge executable found for PDF printing")
    pdf=ROOT/"AGROVANTA_Research_Paper.pdf"; htmlpath=(ROOT/"AGROVANTA_Research_Paper.html").resolve().as_uri()
    temp_profile=ROOT/".browser-pdf-profile"
    temp_pdf=ROOT/"AGROVANTA_Research_Paper.tmp.pdf"
    subprocess.run([str(browser),"--headless=new","--disable-gpu","--disable-software-rasterizer","--disable-features=UseSkiaRenderer","--no-sandbox","--no-pdf-header-footer",f"--user-data-dir={temp_profile}",f"--print-to-pdf={temp_pdf}",htmlpath],check=True,timeout=120,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    if not temp_pdf.is_file() or temp_pdf.stat().st_size < 1000:
        raise RuntimeError("Browser export did not produce a non-empty PDF")
    header=temp_pdf.read_bytes()[:8]
    if not header.startswith(b"%PDF-"):
        raise RuntimeError("Browser export produced an invalid PDF header")
    os.replace(temp_pdf,pdf)

if __name__ == "__main__": main()
