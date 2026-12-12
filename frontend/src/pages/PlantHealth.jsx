import { useEffect, useRef, useState } from 'react'
import { AlertTriangle, CheckCircle2, ImagePlus, Leaf, LoaderCircle, RefreshCw, Upload, X } from 'lucide-react'
import { checkHealth, predictPlantImage } from '../services/api'
import Reveal from '../components/common/Reveal'

const MAX_SIZE = 10 * 1024 * 1024
const SUPPORTED_TYPES = ['image/jpeg', 'image/png', 'image/bmp']

function formatLabel(label) {
  return label
    .replaceAll('___', ' — ')
    .replaceAll('_', ' ')
    .replaceAll('( ', '(')
    .replaceAll(' )', ')')
}

export default function PlantHealth() {
  const inputRef = useRef(null)
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState('')
  const [dragging, setDragging] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)
  const [health, setHealth] = useState(null)

  useEffect(() => {
    checkHealth()
      .then(setHealth)
      .catch((healthError) => setHealth({ model_ready: false, message: healthError.message }))
  }, [])

  useEffect(() => () => {
    if (preview) URL.revokeObjectURL(preview)
  }, [preview])

  function selectFile(nextFile) {
    setError('')
    setResult(null)
    if (!nextFile) return
    if (!SUPPORTED_TYPES.includes(nextFile.type)) {
      setFile(null)
      setPreview('')
      setError('Unsupported format. Choose a JPG, JPEG, PNG or BMP image.')
      return
    }
    if (nextFile.size > MAX_SIZE) {
      setFile(null)
      setPreview('')
      setError('This image exceeds the 10 MB upload limit.')
      return
    }
    if (preview) URL.revokeObjectURL(preview)
    setFile(nextFile)
    setPreview(URL.createObjectURL(nextFile))
  }

  function removeFile() {
    setFile(null)
    setResult(null)
    setError('')
    if (preview) URL.revokeObjectURL(preview)
    setPreview('')
    if (inputRef.current) inputRef.current.value = ''
  }

  async function analyseImage() {
    if (!file || loading) return
    setLoading(true)
    setError('')
    setResult(null)
    try {
      setResult(await predictPlantImage(file))
    } catch (predictionError) {
      setError(predictionError.message)
    } finally {
      setLoading(false)
    }
  }

  function handleDrop(event) {
    event.preventDefault()
    setDragging(false)
    selectFile(event.dataTransfer.files?.[0])
  }

  return (
    <div className="page plant-page">
      <Reveal as="section" className="page-hero compact">
        <div className="container">
          <p className="eyebrow">PLANT HEALTH ANALYSIS</p>
          <h1>Understand the health of your plants.</h1>
          <p>Upload a clear image of a plant leaf to explore potential disease-class matches identified by our deep learning model.</p>
          <div className="notice-inline"><AlertTriangle size={18} /> This experimental model provides candidate predictions, not a confirmed agricultural diagnosis.</div>
        </div>
      </Reveal>

      <Reveal as="section" className="container analysis-layout">
        <div className="upload-column">
          <div className="panel-heading">
            <div><span className="step-kicker">01</span><h2>Upload an image</h2></div>
            {health?.model_ready === false && <span className="service-status offline">Model unavailable</span>}
            {health?.model_ready === true && <span className="service-status"><CheckCircle2 size={14} /> Model ready</span>}
          </div>

          {!preview ? (
            <div
              className={dragging ? 'dropzone dragging' : 'dropzone'}
              role="button"
              tabIndex={0}
              aria-label="Upload a plant image"
              onKeyDown={(event) => {
                if (event.key === 'Enter' || event.key === ' ') {
                  event.preventDefault()
                  inputRef.current?.click()
                }
              }}
              onDragEnter={(event) => { event.preventDefault(); setDragging(true) }}
              onDragOver={(event) => { event.preventDefault(); setDragging(true) }}
              onDragLeave={() => setDragging(false)}
              onDrop={handleDrop}
              onClick={() => inputRef.current?.click()}
            >
              <div className="upload-icon"><ImagePlus size={32} /></div>
              <h3>Drop a plant image here</h3>
              <p>or browse from your device</p>
              <span className="browse-button"><Upload size={17} /> Choose image</span>
              <small>JPG, JPEG, PNG or BMP · Maximum 10 MB</small>
              <input
                ref={inputRef}
                type="file"
                accept=".jpg,.jpeg,.png,.bmp,image/jpeg,image/png,image/bmp"
                onChange={(event) => selectFile(event.target.files?.[0])}
                aria-label="Choose plant image"
              />
            </div>
          ) : (
            <div className="image-preview">
              <img src={preview} alt="Uploaded plant preview" />
              <div className="preview-actions">
                <button type="button" onClick={() => inputRef.current?.click()}><RefreshCw size={16} /> Replace</button>
                <button type="button" onClick={removeFile}><X size={16} /> Remove</button>
              </div>
              <input
                ref={inputRef}
                type="file"
                accept=".jpg,.jpeg,.png,.bmp,image/jpeg,image/png,image/bmp"
                onChange={(event) => selectFile(event.target.files?.[0])}
                aria-label="Replace plant image"
              />
            </div>
          )}

          {error && <div className="error-banner" role="alert"><AlertTriangle size={18} /><span>{error}</span></div>}

          <button
            className="button primary analyse-button"
            type="button"
            disabled={!file || loading}
            onClick={analyseImage}
          >
            {loading ? <><LoaderCircle className="spin" size={18} /> Analysing image...</> : 'Analyse Image'}
          </button>
        </div>

        <div className="results-column" aria-live="polite">
          <div className="panel-heading">
            <div><span className="step-kicker">02</span><h2>Candidate results</h2></div>
          </div>
          {!result && !loading && (
            <div className="empty-results">
              <div className="empty-orbit"><Leaf aria-hidden="true" size={30} /></div>
              <h3>Results will appear here</h3>
              <p>Upload and analyse an image to view the model's three leading candidate classes.</p>
            </div>
          )}
          {loading && (
            <div className="loading-results">
              <LoaderCircle className="spin" size={28} />
              <p>Processing image with the research model...</p>
            </div>
          )}
          {result && (
            <div className="prediction-results">
              <div className="abstention-banner">
                <AlertTriangle size={20} />
                <div>
                  <h3>Automated diagnosis is not confirmed.</h3>
                  <p>The model identified possible class matches, but its scores are not calibrated and a validated decision threshold has not yet been established.</p>
                </div>
              </div>
              {result.top_k?.length > 0 && (
                <div className="candidate-list">
                  {result.top_k.map((item, index) => (
                    <div className="candidate" key={item.class_index}>
                      <div className="candidate-rank">{String(index + 1).padStart(2, '0')}</div>
                      <div className="candidate-detail">
                        <div className="candidate-label">
                          <h3>{formatLabel(item.label)}</h3>
                          <strong>{(item.score * 100).toFixed(2)}%</strong>
                        </div>
                        <div className="score-track" aria-label={`Uncalibrated model score ${((item.score || 0) * 100).toFixed(2)} percent`}>
                          <span style={{ width: `${Math.max(2, item.score * 100)}%` }} />
                        </div>
                        <p>Uncalibrated model score</p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </Reveal>

      <Reveal as="section" className="container responsible-notice">
        <AlertTriangle size={20} />
        <p><strong>Responsible use</strong><br />This research prototype provides experimental image-based predictions. It is not a substitute for professional agricultural diagnosis or official agricultural guidance.</p>
      </Reveal>
    </div>
  )
}
