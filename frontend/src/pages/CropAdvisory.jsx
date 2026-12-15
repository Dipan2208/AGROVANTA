import { lazy, Suspense, useEffect, useMemo, useRef, useState } from 'react'
import {
  Award,
  CloudRain,
  Copy,
  Download,
  Droplets,
  Languages,
  Leaf,
  Map,
  MapPin,
  Search,
  ShieldCheck,
  Sprout,
  Thermometer,
  Volume2,
  VolumeX,
} from 'lucide-react'
import Reveal from '../components/common/Reveal'
import { useLanguage, supportedLanguages } from '../context/LanguageContext'
import { INDIA_STATE_BY_CODE, INDIA_STATES } from '../data/geography/indiaStates'
import {
  ATLAS_CROP_DATA,
  ATLAS_CROP_NAMES,
  ATLAS_STATE_NAMES,
  ATLAS_UI_STRINGS,
} from '../data/agriculture/atlasCropData'

const IndiaCropMap = lazy(() => import('../components/maps/IndiaCropMap'))

const ATLAS_NAME_BY_STATE_CODE = {
  35: 'Andaman & Nicobar Islands',
  38: 'Dadra & Nagar Haveli and Daman & Diu',
  1: 'Jammu & Kashmir',
}

const stageIcons = [Leaf, Sprout, Award, Droplets, ShieldCheck, Leaf]

function cropName(crop, language) {
  if (language === 'en') return crop
  const entry = ATLAS_CROP_NAMES[crop]
  if (entry?.[language]) return `${entry[language]} (${crop})`
  return crop
}

function stateName(state, language) {
  return ATLAS_STATE_NAMES[state]?.[language] || state
}

function advisoryName(crop, language) {
  if (language === 'en') return crop.advisory
  return crop[`advisory_${language}`] || crop.advisory
}

export default function CropAdvisory() {
  const { language, setLanguage } = useLanguage()
  const ui = ATLAS_UI_STRINGS[language] || ATLAS_UI_STRINGS.en
  const [selectedStateName, setSelectedStateName] = useState('Andhra Pradesh')
  const [selectedStateCode, setSelectedStateCode] = useState('28')
  const [selectedCropIndex, setSelectedCropIndex] = useState(0)
  const [query, setQuery] = useState('')
  const [season, setSeason] = useState('ALL')
  const [isSpeaking, setIsSpeaking] = useState(false)
  const [notice, setNotice] = useState('')
  const utteranceRef = useRef(null)

  const stateInfo = ATLAS_CROP_DATA[selectedStateName]

  useEffect(() => () => {
    if ('speechSynthesis' in window) window.speechSynthesis.cancel()
  }, [])

  const filteredStates = useMemo(() => {
    const needle = query.trim().toLowerCase()
    return Object.entries(ATLAS_CROP_DATA).filter(([name, info]) => {
      const localName = stateName(name, language).toLowerCase()
      const crops = info.crops.map((item) => `${item.name} ${cropName(item.name, language)}`).join(' ').toLowerCase()
      const matchesQuery = !needle || name.toLowerCase().includes(needle) || localName.includes(needle) || crops.includes(needle)
      const matchesSeason = season === 'ALL' || info.crops.some((item) => item.season.toLowerCase().includes(season.toLowerCase()))
      return matchesQuery && matchesSeason
    })
  }, [language, query, season])

  const displayedCrops = useMemo(() => {
    if (season === 'ALL') return stateInfo.crops
    const matches = stateInfo.crops.filter((item) => item.season === season)
    return matches.length ? matches : stateInfo.crops
  }, [stateInfo, season])

  useEffect(() => {
    setSelectedCropIndex(0)
  }, [selectedStateName, season])

  const activeCrop = displayedCrops[Math.min(selectedCropIndex, displayedCrops.length - 1)]
  const stageLabels = ui.stages

  function selectAtlasState(name, fly = false) {
    if (!ATLAS_CROP_DATA[name]) return
    if ('speechSynthesis' in window) window.speechSynthesis.cancel()
    setIsSpeaking(false)
    setSelectedStateName(name)
    setSelectedStateCode(
      INDIA_STATES.find((state) => {
        if (name === 'Jammu & Kashmir') return state.code === '1'
        if (name === 'Andaman & Nicobar Islands') return state.code === '35'
        if (name === 'Dadra & Nagar Haveli and Daman & Diu') return state.code === '38'
        return state.name === name
      })?.code || null,
    )
  }

  function selectMapState(code) {
    const existing = INDIA_STATE_BY_CODE.get(String(code))
    const name = ATLAS_NAME_BY_STATE_CODE[String(code)]
      || existing?.name
      || null
    if (name && ATLAS_CROP_DATA[name]) selectAtlasState(name)
  }

  function toggleSpeech() {
    if (!('speechSynthesis' in window)) {
      setNotice(ui.speechUnsupported)
      return
    }
    if (isSpeaking) {
      window.speechSynthesis.cancel()
      setIsSpeaking(false)
      return
    }
    const langCodes = { en: 'en-IN', hi: 'hi-IN', bn: 'bn-IN', te: 'te-IN', ta: 'ta-IN', pa: 'pa-IN' }
    const utterance = new SpeechSynthesisUtterance(
      `${stateName(selectedStateName, language)}. ${cropName(activeCrop.name, language)}. ${advisoryName(activeCrop, language)}`,
    )
    utterance.lang = langCodes[language] || 'en-IN'
    utterance.rate = 0.95
    utterance.onend = () => setIsSpeaking(false)
    utterance.onerror = () => setIsSpeaking(false)
    utteranceRef.current = utterance
    setIsSpeaking(true)
    window.speechSynthesis.speak(utterance)
  }

  async function copyRoadmap() {
    const summary = [
      `${stateName(selectedStateName, language)} (${selectedStateName}) — ${cropName(activeCrop.name, language)} [${activeCrop.season}]`,
      `${ui.tempRange}: ${activeCrop.temp} | ${ui.rainfall}: ${activeCrop.rain} | ${ui.soilPh}: ${activeCrop.soil}`,
      `${ui.recVarieties}: ${activeCrop.varieties.join(', ')}`,
      `${stageLabels.s1}: ${activeCrop.roadmap.s1}`,
      `${stageLabels.s2}: ${activeCrop.roadmap.s2}`,
      `${stageLabels.s3}: ${activeCrop.roadmap.s3}`,
      `${stageLabels.s4}: ${activeCrop.roadmap.s4}`,
      `${stageLabels.s5}: ${activeCrop.roadmap.s5}`,
      `${stageLabels.s6}: ${activeCrop.roadmap.s6}`,
      `${ui.proTipTitle}: ${advisoryName(activeCrop, language)}`,
    ].join('\n')
    try {
      await navigator.clipboard.writeText(summary)
      setNotice(ui.copiedToast)
    } catch {
      setNotice('Copy is unavailable in this browser.')
    }
  }

  function downloadStateJson() {
    const payload = {
      verificationStatus: 'reference-atlas-entry',
      verified: false,
      state: selectedStateName,
      localizedName: stateName(selectedStateName, language),
      data: stateInfo,
    }
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = `${selectedStateName.toLowerCase().replace(/[^a-z0-9]+/g, '_')}_crop_atlas.json`
    document.body.appendChild(anchor)
    anchor.click()
    anchor.remove()
    URL.revokeObjectURL(url)
    setNotice(ui.downloadedToast)
  }

  const stages = [
    [stageLabels.s1, activeCrop.roadmap.s1],
    [stageLabels.s2, activeCrop.roadmap.s2],
    [stageLabels.s3, activeCrop.roadmap.s3],
    [stageLabels.s4, activeCrop.roadmap.s4],
    [stageLabels.s5, activeCrop.roadmap.s5],
    [stageLabels.s6, activeCrop.roadmap.s6],
  ]

  return (
    <div className="page inner-page atlas-page">
      <section className="atlas-toolbar">
        <div className="atlas-brand">
          <span className="atlas-brand-mark"><Map size={21} aria-hidden="true" /></span>
          <div>
            <p>{ui.appTitle}</p>
            <span>{ui.appSubtitle}</span>
          </div>
        </div>
        <label className="atlas-search">
          <Search size={16} />
          <input
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder={ui.searchPlaceholder}
          />
        </label>
        <select
          className="atlas-season"
          value={season}
          onChange={(event) => setSeason(event.target.value)}
          aria-label="Filter by season"
        >
          <option value="ALL">{ui.allSeasons}</option>
          <option value="Kharif">Kharif</option>
          <option value="Rabi">Rabi</option>
          <option value="Perennial">Perennial</option>
        </select>
        <label className="atlas-language" title="Atlas language">
          <Languages size={16} />
          <span className="sr-only">Atlas language</span>
          <select value={language} onChange={(event) => setLanguage(event.target.value)}>
            {supportedLanguages.map((item) => (
              <option key={item.code} value={item.code}>{item.nativeName}</option>
            ))}
          </select>
        </label>
      </section>

      {notice && (
        <div className="atlas-notice" role="status">
          {notice}
          <button type="button" onClick={() => setNotice('')} aria-label="Dismiss">×</button>
        </div>
      )}

      <main className="atlas-workspace">
        <aside className="atlas-state-panel">
          <div className="atlas-panel-heading">
            <span><MapPin size={15} /> {ui.sidebarHeading}</span>
            <b>{filteredStates.length}</b>
          </div>
          <div className="atlas-state-list">
            {filteredStates.map(([name, info]) => (
              <button
                type="button"
                key={name}
                className={name === selectedStateName ? 'active' : ''}
                onClick={() => selectAtlasState(name)}
              >
                <span>
                  <strong>{stateName(name, language)}</strong>
                  <small>{info.type === 'State' ? ui.stateLabel : ui.utLabel}</small>
                </span>
                <em>{cropName(info.crops[0].name, language)}</em>
              </button>
            ))}
          </div>
        </aside>

        <section className="atlas-map-column">
          <Suspense fallback={<div className="atlas-map-loading">Loading India map…</div>}>
            <IndiaCropMap
              cropName={activeCrop.name}
              selectedStateCode={selectedStateCode}
              onStateChange={selectMapState}
            />
          </Suspense>
        </section>

        <aside className="atlas-detail-panel" aria-live="polite">
          <div className="atlas-detail-heading">
            <div>
              <span>{stateInfo.type === 'State' ? ui.stateLabel : ui.utLabel}</span>
              <h1>{stateName(selectedStateName, language)}</h1>
              {language !== 'en' && <small>{selectedStateName}</small>}
            </div>
            <div className="atlas-actions">
              <button type="button" onClick={toggleSpeech} aria-label={isSpeaking ? ui.stopBtn : ui.listenBtn}>
                {isSpeaking ? <VolumeX size={16} /> : <Volume2 size={16} />}
                <span>{isSpeaking ? ui.stopBtn : ui.listenBtn}</span>
              </button>
              <button type="button" onClick={copyRoadmap} aria-label={ui.copyBtn}><Copy size={16} /></button>
              <button type="button" onClick={downloadStateJson} aria-label={ui.downloadBtn}><Download size={16} /></button>
            </div>
          </div>

          <div className="atlas-soils">
            <b>{ui.dominantSoils}</b>
            {stateInfo.soils.map((soil) => <span key={soil}>{soil}</span>)}
          </div>

          <div className="atlas-crop-tabs">
            <b>{ui.selectCrop}</b>
            <div>
              {displayedCrops.map((crop, index) => (
                <button
                  type="button"
                  key={`${crop.name}-${index}`}
                  className={index === selectedCropIndex ? 'active' : ''}
                  onClick={() => setSelectedCropIndex(index)}
                >
                  <span>{cropName(crop.name, language)}</span>
                  <small>{crop.season}</small>
                </button>
              ))}
            </div>
          </div>

          <div className="atlas-metrics">
            <article><Thermometer size={16} /><span>{ui.tempRange}</span><strong>{activeCrop.temp}</strong></article>
            <article><CloudRain size={16} /><span>{ui.rainfall}</span><strong>{activeCrop.rain}</strong></article>
            <article><Droplets size={16} /><span>{ui.humidity}</span><strong>{activeCrop.hum}</strong></article>
            <article><Leaf size={16} /><span>{ui.soilPh}</span><strong>{activeCrop.soil}</strong></article>
          </div>

          <section className="atlas-varieties">
            <b><Award size={15} /> {ui.recVarieties}</b>
            <div>{activeCrop.varieties.map((variety) => <span key={variety}>{variety}</span>)}</div>
          </section>

          <section className="atlas-advisory">
            <b>{ui.proTipTitle}</b>
            <p>{advisoryName(activeCrop, language)}</p>
          </section>

          <section className="atlas-roadmap">
            <h2>{ui.roadmapHeading}</h2>
            {stages.map(([label, text], index) => {
              const StageIcon = stageIcons[index]
              return (
                <article key={label}>
                  <StageIcon size={16} />
                  <div><b>{label}</b><p>{text}</p></div>
                </article>
              )
            })}
          </section>
        </aside>
      </main>

      <Reveal as="div" className="atlas-footnote">
        <ShieldCheck size={17} />
        <p>
          <strong>Research prototype.</strong> The reference atlas is a regional navigation and study aid, not a source-verified treatment recommendation.
        </p>
      </Reveal>
    </div>
  )
}
