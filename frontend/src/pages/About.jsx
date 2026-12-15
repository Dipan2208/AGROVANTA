import { ArrowRight, Check, CircleDashed, FlaskConical, Network, ShieldCheck } from 'lucide-react'
import { Link } from 'react-router-dom'
import Reveal from '../components/common/Reveal'

const objectives = [
  'Develop and evaluate image-based plant disease classification.',
  'Investigate multilingual language identification and query understanding.',
  'Explore extraction of crops, symptoms and agricultural intent.',
  'Study how text and image evidence can be interpreted together.',
  'Curate source-grounded agricultural knowledge.',
  'Communicate uncertainty instead of implying a confirmed diagnosis.',
]

const pipeline = [
  { index: '01', title: 'Farmer input', text: 'Plant image today; multilingual text queries are a research direction.', status: 'Image input implemented' },
  { index: '02', title: 'Analysis', text: 'MobileNetV2 ranks candidate classes for an uploaded image.', status: 'Image inference implemented' },
  { index: '03', title: 'Context & retrieval', text: 'Language processing and trusted agricultural retrieval are proposed components.', status: 'Under research' },
  { index: '04', title: 'Careful assistance', text: 'Future responses should be source-grounded and communicate uncertainty.', status: 'Proposed direction' },
]

export default function About() {
  return (
    <div className="page inner-page about-page">
      <Reveal as="section" className="about-masthead">
        <div className="container about-masthead-grid">
          <div className="about-masthead-copy">
            <p className="eyebrow">ABOUT AGROVANTA · RESEARCH PLATFORM</p>
            <h1>Research tools for clearer agricultural information.</h1>
            <p>AGROVANTA brings together Crop Doctor, Ask AGROVANTA and AGROVANTA Atlas. The research explores deep learning and agricultural information while staying transparent about what each prototype tool can and cannot do.</p>
          </div>
          <div className="about-masthead-card">
            <span className="about-card-emblem"><FlaskConical size={26} /></span>
            <span className="about-card-label">RESEARCH FOCUS</span>
            <strong>Field to insight</strong>
            <p>Crop Doctor, Ask AGROVANTA and AGROVANTA Atlas bring image screening, questions and crop references into one research platform.</p>
          </div>
        </div>
      </Reveal>

      <Reveal as="section" className="container about-motivation">
        <div className="about-motivation-title">
          <p className="eyebrow">THE PROBLEM WE EXPLORE</p>
          <h2>Crop challenges are visual, contextual and local.</h2>
        </div>
        <div className="about-motivation-copy">
          <p>Farmers may need to describe symptoms, share an image and find understandable information at the same time. A text interface alone can miss visual clues; an image classifier alone cannot account for a farmer’s wider context.</p>
          <p>This project connects image screening in Crop Doctor with agricultural questions in Ask AGROVANTA and crop references in AGROVANTA Atlas. These tools help people explore information; they do not replace local expert advice or establish a diagnosis.</p>
          <Link className="about-inline-link" to="/crop-advisory">Explore AGROVANTA Atlas <ArrowRight size={16} /></Link>
        </div>
      </Reveal>

      <Reveal as="section" className="about-implementation">
        <div className="container implementation-grid">
          <div className="implementation-heading">
            <p className="eyebrow">CURRENT IMPLEMENTATION</p>
            <h2>Crop Doctor screens plant images.</h2>
            <p>Upload an image to review candidate classes and scores from the experimental image model. Results are not confirmed diagnoses. Ask AGROVANTA and AGROVANTA Atlas provide separate ways to explore agricultural questions and crop references.</p>
            <Link to="/plant-health" className="about-inline-link">Explore Crop Doctor <ArrowRight size={16} /></Link>
          </div>
          <div className="implementation-facts">
            <article><span className="fact-icon"><Check size={18} /></span><div><strong>MobileNetV2</strong><p>Fine-tuned plant image classifier</p></div></article>
            <article><span className="fact-icon"><Check size={18} /></span><div><strong>38 output classes</strong><p>Plant disease and healthy-leaf categories</p></div></article>
            <article><span className="fact-icon"><Check size={18} /></span><div><strong>FastAPI service</strong><p>Health check and multipart image prediction API</p></div></article>
            <article><span className="fact-icon"><Check size={18} /></span><div><strong>React + Vite frontend</strong><p>Responsive user interface for the research prototype</p></div></article>
          </div>
        </div>
        <div className="container evaluation-callout">
          <div className="evaluation-number">97.37<small>%</small></div>
          <div className="evaluation-copy">
            <span>HELD-OUT PLANTVILLAGE EVALUATION</span>
            <p>Accuracy on the project’s documented 8,146-image test split across 38 classes. This is a dataset result—not a measure of field performance or expert-confirmed diagnosis.</p>
          </div>
          <ShieldCheck size={25} aria-hidden="true" />
        </div>
      </Reveal>

      <Reveal as="section" className="container about-architecture">
        <div className="about-section-heading">
          <p className="eyebrow">PROPOSED SYSTEM ARCHITECTURE</p>
          <h2>Built in stages. Evaluated at every step.</h2>
          <p>The image path is operational; the rest of the workflow represents the intended research direction.</p>
        </div>
        <div className="architecture-timeline">
          {pipeline.map((stage) => (
            <article key={stage.index}>
              <span className="timeline-index">{stage.index}</span>
              <div><h3>{stage.title}</h3><p>{stage.text}</p><small>{stage.status}</small></div>
            </article>
          ))}
        </div>
      </Reveal>

      <Reveal as="section" className="about-objectives">
        <div className="container about-objectives-inner">
          <div>
            <p className="eyebrow">RESEARCH OBJECTIVES</p>
            <h2>Technology in service of clearer information.</h2>
            <p>Research aims, not claims that all components are already deployed.</p>
          </div>
          <ol>
            {objectives.map((objective) => <li key={objective}>{objective}</li>)}
          </ol>
        </div>
      </Reveal>

      <Reveal as="section" className="container about-status">
        <div className="about-status-heading">
          <p className="eyebrow">PROJECT STATUS</p>
          <h2>Clear about what exists today.</h2>
        </div>
        <div className="status-columns">
          <article className="status-column current">
            <div className="status-column-heading"><Check size={18} /><h3>Implemented</h3></div>
            <ul>
              <li>React + Vite web application</li>
              <li>FastAPI health and prediction endpoints</li>
              <li>MobileNetV2 image inference across 38 classes</li>
              <li>Image upload, candidate scores and abstention notice</li>
            </ul>
          </article>
          <article className="status-column roadmap">
            <div className="status-column-heading"><CircleDashed size={18} /><h3>Research roadmap</h3></div>
            <ul>
              <li>Six-language interaction and translation pipeline</li>
              <li>Language identification and transliteration</li>
              <li>Agricultural intent and entity extraction</li>
              <li>Knowledge retrieval from traceable sources</li>
              <li>Text–image context integration and response generation</li>
            </ul>
          </article>
        </div>
      </Reveal>

      <Reveal as="section" className="about-limits">
        <div className="container about-limits-inner">
          <Network size={31} />
          <div>
            <p className="eyebrow">RESPONSIBLE RESEARCH</p>
            <h2>Predictions are not diagnoses.</h2>
            <p>The image model returns uncalibrated candidate scores and currently abstains from confirming a class. A high score does not establish real-world certainty. The platform is experimental and does not replace agricultural experts, KVK specialists or official agricultural guidance.</p>
          </div>
        </div>
      </Reveal>
    </div>
  )
}
