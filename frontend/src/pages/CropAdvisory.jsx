import { useMemo, useState } from 'react'
import { ArrowUpRight, Check, ChevronRight, CircleAlert, Search, ShieldCheck, Sprout } from 'lucide-react'
import Reveal from '../components/common/Reveal'

const crops = [
  { name: 'Rice', detail: 'Paddy crop' },
  { name: 'Tomato', detail: 'Vegetable crop' },
  { name: 'Cotton', detail: 'Fibre crop' },
  { name: 'Chilli', detail: 'Spice crop' },
  { name: 'Maize', detail: 'Cereal crop' },
]

const stages = [
  'Crop establishment',
  'Vegetative growth',
  'Reproductive development',
  'Maturity & harvest',
]

export default function CropAdvisory() {
  const [query, setQuery] = useState('')
  const [selectedCrop, setSelectedCrop] = useState('Rice')
  const [selectedStage, setSelectedStage] = useState(stages[0])

  const filteredCrops = useMemo(
    () => crops.filter((crop) => crop.name.toLowerCase().includes(query.trim().toLowerCase())),
    [query],
  )

  function chooseCrop(name) {
    setSelectedCrop(name)
    setSelectedStage(stages[0])
  }

  return (
    <div className="page inner-page crop-advisory-page">
      <Reveal as="section" className="page-hero compact crop-hero">
        <div className="container crop-hero-inner">
          <div>
            <p className="eyebrow">CROP INFORMATION · RESEARCH PREVIEW</p>
            <h1>Guidance starts<br />with good sources.</h1>
            <p>Explore the crop advisory framework. Crop-specific recommendations will appear only when verified source material is available.</p>
          </div>
          <div className="crop-hero-note">
            <span className="crop-hero-icon"><Sprout size={24} /></span>
            <p><strong>Source-first by design</strong><br />No unsourced treatments, dosages or seasonal claims.</p>
          </div>
        </div>
      </Reveal>

      <Reveal as="section" className="container crop-workspace">
        <div className="crop-selection">
          <div className="crop-selection-heading">
            <div>
              <p className="eyebrow">01 / SELECT A CROP</p>
              <h2>What are you growing?</h2>
            </div>
            <span className="selection-count">{filteredCrops.length} crops</span>
          </div>
          <label className="crop-search">
            <Search size={18} />
            <span className="sr-only">Search crops</span>
            <input
              type="search"
              placeholder="Search crops"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
            {query && <button type="button" onClick={() => setQuery('')} aria-label="Clear crop search">Clear</button>}
          </label>

          {filteredCrops.length ? (
            <div className="crop-choice-grid">
              {filteredCrops.map((crop, index) => (
                <button
                  type="button"
                  key={crop.name}
                  className={selectedCrop === crop.name ? 'crop-choice selected' : 'crop-choice'}
                  aria-pressed={selectedCrop === crop.name}
                  onClick={() => chooseCrop(crop.name)}
                >
                  <span className={`crop-initial crop-initial-${index % 5}`}>{crop.name.slice(0, 1)}</span>
                  <span className="crop-choice-text"><strong>{crop.name}</strong><small>{crop.detail}</small></span>
                  {selectedCrop === crop.name ? <Check size={17} /> : <ChevronRight size={17} />}
                </button>
              ))}
            </div>
          ) : (
            <div className="crop-search-empty">
              <Search size={22} />
              <strong>No crops match “{query}”</strong>
              <span>Try Rice, Tomato, Cotton, Chilli or Maize.</span>
            </div>
          )}
        </div>

        <div className="crop-detail">
          <div className="crop-detail-heading">
            <div>
              <p className="eyebrow">CROP PROFILE</p>
              <h2>{selectedCrop}</h2>
            </div>
            <span className="research-pill"><span /> Source review in progress</span>
          </div>

          <div className="crop-content-notice">
            <CircleAlert size={20} />
            <div>
              <strong>Crop-specific guidance is not available yet.</strong>
              <p>We are preparing this profile for source-verified information. The sections below are a navigation framework, not crop recommendations.</p>
            </div>
          </div>

          <div className="crop-stage-section">
            <div className="crop-subheading">
              <span>02</span><h3>Growth-stage framework</h3>
            </div>
            <p className="framework-caption">Broad stage labels only. Crop-specific stages and advice require verified references.</p>
            <div className="stage-tabs" role="tablist" aria-label={`${selectedCrop} growth-stage framework`}>
              {stages.map((stage, index) => (
                <button
                  type="button"
                  key={stage}
                  role="tab"
                  aria-selected={selectedStage === stage}
                  className={selectedStage === stage ? 'stage-tab active' : 'stage-tab'}
                  onClick={() => setSelectedStage(stage)}
                >
                  <span>{String(index + 1).padStart(2, '0')}</span>{stage}
                </button>
              ))}
            </div>
            <div className="stage-empty" role="tabpanel">
              <span className="stage-index">{String(stages.indexOf(selectedStage) + 1).padStart(2, '0')}</span>
              <div><strong>{selectedStage}</strong><p>Verified {selectedCrop.toLowerCase()} information for this stage has not been added.</p></div>
            </div>
          </div>

          <div className="crop-topic-grid">
            <article className="crop-topic">
              <span className="crop-topic-number">03</span>
              <h3>Common problems</h3>
              <p>Disease and pest information will be shown after its source and crop relevance have been checked.</p>
              <span className="topic-status"><ShieldCheck size={14} /> Awaiting verification</span>
            </article>
            <article className="crop-topic">
              <span className="crop-topic-number">04</span>
              <h3>Preventive practices</h3>
              <p>No crop-specific preventive practices are published here yet. We will not substitute generic advice.</p>
              <span className="topic-status"><ShieldCheck size={14} /> Awaiting verification</span>
            </article>
          </div>

          <div className="crop-attribution">
            <div className="attribution-symbol"><ShieldCheck size={19} /></div>
            <div className="attribution-copy">
              <span>Source attribution</span>
              <p>No source has been attached to a {selectedCrop.toLowerCase()} advisory yet. Each factual advisory will identify its source organisation and publication.</p>
            </div>
            <a href="https://icar.org.in/en/farmers-corner/introduction" target="_blank" rel="noreferrer">
              Visit ICAR Farmers Corner <ArrowUpRight size={16} />
            </a>
          </div>
          <p className="crop-source-caveat">ICAR Farmers Corner is a general official resource, not a crop-specific source for the empty sections above.</p>
        </div>
      </Reveal>

      <Reveal as="section" className="container crop-page-footnote">
        <ShieldCheck size={18} />
        <p><strong>Research prototype.</strong> This page does not provide official agricultural advice. For field-specific decisions, consult a qualified agricultural expert or the appropriate local extension service.</p>
      </Reveal>
    </div>
  )
}
