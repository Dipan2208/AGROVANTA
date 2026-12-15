import { useCallback, useEffect, useId, useMemo, useRef, useState } from 'react'
import { RotateCcw, Search, ShieldCheck, Sprout } from 'lucide-react'
import L from 'leaflet'
import { GeoJSON, MapContainer, ZoomControl, useMap } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import {
  INDIA_BOUNDARY_SOURCE,
  INDIA_STATE_BY_CODE,
  INDIA_STATES,
} from '../../data/geography/indiaStates'
import { getRegionalCropRecords } from '../../data/agriculture/regionalCropRecords'

const boundaryDataUrl = `${import.meta.env.BASE_URL}data/india-states.geojson`

function FitIndiaBounds({ bounds, resetKey }) {
  const map = useMap()

  useEffect(() => {
    if (bounds?.isValid()) {
      map.fitBounds(bounds, { padding: [24, 24], maxZoom: 5, animate: false })
    }
  }, [bounds, map, resetKey])

  return null
}

function KeepMapSized() {
  const map = useMap()

  useEffect(() => {
    const container = map.getContainer()
    if (typeof ResizeObserver === 'undefined') {
      map.invalidateSize({ pan: false })
      return undefined
    }

    const observer = new ResizeObserver(() => map.invalidateSize({ pan: false }))
    observer.observe(container)
    map.invalidateSize({ pan: false })

    return () => observer.disconnect()
  }, [map])

  return null
}

function hasValidPolygonCoordinates(geometry) {
  if (!['Polygon', 'MultiPolygon'].includes(geometry?.type)) return false

  const polygons = geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates
  if (!Array.isArray(polygons) || !polygons.length) return false

  return polygons.every((polygon) => (
    Array.isArray(polygon)
    && polygon.length > 0
    && polygon.every((ring) => {
      if (!Array.isArray(ring) || ring.length < 4) return false
      const validPositions = ring.every((position) => (
        Array.isArray(position)
        && Number.isFinite(position[0])
        && Number.isFinite(position[1])
        && Math.abs(position[0]) <= 180
        && Math.abs(position[1]) <= 90
      ))
      if (!validPositions) return false

      const first = ring[0]
      const last = ring[ring.length - 1]
      return first[0] === last[0] && first[1] === last[1]
    })
  ))
}

function stateStyle(isSelected) {
  return {
    color: isSelected ? '#173F32' : '#829782',
    weight: isSelected ? 2.5 : 1,
    opacity: 1,
    fillColor: isSelected ? '#9CB49C' : '#DCE7D8',
    fillOpacity: isSelected ? 0.96 : 0.82,
  }
}

function validateBoundaryCollection(data) {
  if (data?.type !== 'FeatureCollection' || !Array.isArray(data.features)) {
    throw new Error('The local boundary file is not a GeoJSON FeatureCollection.')
  }

  const features = data.features.filter((feature) => {
    const code = String(feature?.properties?.State_LGD ?? '')
    return INDIA_STATE_BY_CODE.has(code)
  })
  const codes = new Set(features.map((feature) => String(feature.properties.State_LGD)))

  if (features.length !== INDIA_STATES.length || codes.size !== INDIA_STATES.length) {
    throw new Error(`Expected one boundary for each of the ${INDIA_STATES.length} states and union territories.`)
  }

  if (features.some((feature) => !feature.geometry?.coordinates)) {
    throw new Error('One or more state boundaries have missing geometry.')
  }
  if (features.some((feature) => feature.type !== 'Feature' || !hasValidPolygonCoordinates(feature.geometry))) {
    throw new Error('One or more state boundaries have invalid polygon geometry.')
  }

  return { ...data, features }
}

export default function IndiaCropMap({
  cropName,
  selectedStateCode,
  onStateChange,
}) {
  const searchId = useId()
  const [query, setQuery] = useState('')
  const [boundaries, setBoundaries] = useState(null)
  const [loadError, setLoadError] = useState('')
  const [loadAttempt, setLoadAttempt] = useState(0)
  const [resetKey, setResetKey] = useState(0)
  const selectedState = INDIA_STATE_BY_CODE.get(String(selectedStateCode ?? ''))
  const selectStateRef = useRef(onStateChange)
  const styleRef = useRef((feature) => stateStyle(
    String(feature?.properties?.State_LGD) === String(selectedStateCode ?? ''),
  ))
  const regionalRecords = useMemo(
    () => getRegionalCropRecords({ stateCode: selectedStateCode, crop: cropName }),
    [selectedStateCode, cropName],
  )

  useEffect(() => {
    selectStateRef.current = onStateChange
  }, [onStateChange])

  useEffect(() => {
    const controller = new AbortController()

    async function loadBoundaries() {
      setLoadError('')
      setBoundaries(null)

      try {
        const response = await fetch(boundaryDataUrl, { signal: controller.signal })
        if (!response.ok) {
          throw new Error(`Boundary data request failed with HTTP ${response.status}.`)
        }
        const data = validateBoundaryCollection(await response.json())
        setBoundaries(data)
      } catch (error) {
        if (error.name !== 'AbortError') {
          setLoadError(error.message || 'The local state boundaries could not be loaded.')
        }
      }
    }

    loadBoundaries()
    return () => controller.abort()
  }, [loadAttempt])

  const filteredStates = useMemo(() => {
    const normalizedQuery = query.trim().toLocaleLowerCase()
    if (!normalizedQuery) return []
    return INDIA_STATES.filter((state) => state.name.toLocaleLowerCase().includes(normalizedQuery))
  }, [query])

  const bounds = useMemo(
    () => boundaries ? L.geoJSON(boundaries).getBounds() : null,
    [boundaries],
  )

  const stylesForSelection = useMemo(
    () => (feature) => stateStyle(
      String(feature?.properties?.State_LGD) === String(selectedStateCode ?? ''),
    ),
    [selectedStateCode],
  )
  styleRef.current = stylesForSelection

  const onEachFeature = useCallback((feature, layer) => {
    const code = String(feature.properties.State_LGD)
    const state = INDIA_STATE_BY_CODE.get(code)
    if (!state) return

    layer.options.title = state.name
    layer.bindTooltip(state.name, {
      className: 'india-state-tooltip',
      direction: 'auto',
      sticky: true,
    })

    const onKeyDown = (event) => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault()
        selectStateRef.current(code)
      }
    }

    layer.on({
      mouseover: () => layer.setStyle({
        color: '#BD795A',
        weight: 2.5,
        fillColor: '#BD795A',
        fillOpacity: 0.8,
      }),
      mouseout: () => layer.setStyle(styleRef.current(feature)),
      click: () => selectStateRef.current(code),
      add: () => {
        const path = layer.getElement()
        if (path) {
          path.setAttribute('role', 'button')
          path.setAttribute('aria-label', `Select ${state.name}, ${state.type}`)
          path.addEventListener('keydown', onKeyDown)
          layer.once('remove', () => path.removeEventListener('keydown', onKeyDown))
        }
      },
    })
  }, [])

  function chooseState(state) {
    onStateChange(state.code)
    setQuery('')
  }

  function resetToIndia() {
    onStateChange(null)
    setQuery('')
    setResetKey((current) => current + 1)
  }

  return (
    <div className="india-map-workspace">
      <div className="india-map-column">
        <div className="india-map-controls">
          <div className="india-state-search">
            <label htmlFor={searchId}>Search a state or union territory</label>
            <div className="india-state-search-input">
              <Search size={17} aria-hidden="true" />
              <input
                id={searchId}
                type="search"
                placeholder="Type a state or UT name"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                autoComplete="off"
                aria-describedby={`${searchId}-hint`}
              />
              {query && (
                <button type="button" onClick={() => setQuery('')} aria-label="Clear state search">
                  Clear
                </button>
              )}
            </div>
            <span id={`${searchId}-hint`} className="india-search-hint">
              Search the 28 states and 8 union territories.
            </span>
            {query.trim() && (
              <div className="india-state-search-results" role="status">
                {filteredStates.length ? filteredStates.slice(0, 8).map((state) => (
                  <button
                    key={state.code}
                    type="button"
                    className={selectedStateCode === state.code ? 'selected' : ''}
                    onClick={() => chooseState(state)}
                  >
                    <span>{state.name}</span>
                    <small>{state.type}</small>
                  </button>
                )) : <p>No state or union territory matches “{query}”.</p>}
              </div>
            )}
          </div>
          <button type="button" className="india-map-reset" onClick={resetToIndia}>
            <RotateCcw size={15} aria-hidden="true" />
            Reset to India
          </button>
        </div>

        <div className="india-map-frame" role="region" aria-label="Interactive India state and union territory map">
          {boundaries && bounds?.isValid() ? (
            <MapContainer
              center={bounds.getCenter()}
              zoom={4}
              minZoom={3}
              maxZoom={9}
              zoomControl={false}
              className="india-leaflet-map"
              scrollWheelZoom={false}
            >
              <KeepMapSized />
              <FitIndiaBounds bounds={bounds} resetKey={resetKey} />
              <ZoomControl position="topright" />
              <GeoJSON
                data={boundaries}
                style={stylesForSelection}
                onEachFeature={onEachFeature}
              />
            </MapContainer>
          ) : (
            <div className="india-map-status" role={loadError ? 'alert' : 'status'}>
              {loadError ? (
                <>
                  <strong>State boundaries could not be loaded.</strong>
                  <p>{loadError}</p>
                  <button type="button" className="text-button" onClick={() => setLoadAttempt((value) => value + 1)}>
                    Try loading again
                  </button>
                </>
              ) : (
                <><span className="map-loading-mark"><Sprout size={24} /></span><strong>Loading India’s state boundaries…</strong></>
              )}
            </div>
          )}
          <div className="india-map-legend" aria-label="Map legend">
            <span><i className="map-legend-swatch" /> Administrative boundary</span>
            <span><i className="map-legend-swatch selected" /> Selected region</span>
          </div>
        </div>
        <p className="india-map-explainer">
          Boundary outlines are administrative only. Map colours do not show crop presence, production or suitability.
        </p>
      </div>

      <aside className="india-region-panel" aria-live="polite">
        <div className="india-region-panel-heading">
          <span className="india-region-label">Selected region</span>
          <span className="india-region-count">36 areas</span>
        </div>
        {selectedState ? (
          <>
            <h3>{selectedState.name}</h3>
            <p className="india-region-type">{selectedState.type} · administrative boundary</p>
          </>
        ) : (
          <>
            <h3>Choose a place to begin</h3>
            <p className="india-region-type">Select a state or union territory on the map or search above.</p>
          </>
        )}

        <div className="india-region-crop">
          <span className="india-region-label">Regional crop information</span>
          <strong>{cropName}</strong>
          {regionalRecords.length ? (
            <div className="india-region-records">
              {regionalRecords.map((record) => (
                <article key={record.id} className="india-region-record">
                  <span>{record.kind}{record.year ? ` · ${record.year}` : ''}</span>
                  {record.summary && <p>{record.summary}</p>}
                  <a href={record.source.url} target="_blank" rel="noreferrer">
                    {record.source.organization}: {record.source.title}
                  </a>
                </article>
              ))}
            </div>
          ) : (
            <div className="india-region-empty">
              <span className="india-region-empty-icon"><Sprout size={18} /></span>
              <p><strong>No verified regional records are connected yet.</strong></p>
              <p>Crop distribution, seasons, soil information and district records are not included in this map stage.</p>
            </div>
          )}
        </div>

        <div className="india-region-data-note">
          <ShieldCheck size={16} aria-hidden="true" />
          <p>Administrative boundaries are separate from agricultural datasets. No regional recommendation is inferred here.</p>
        </div>
      </aside>

      <div className="india-boundary-attribution">
        <div className="india-boundary-attribution-mark"><ShieldCheck size={17} aria-hidden="true" /></div>
        <div>
          <strong>Boundary source and reuse</strong>
          <p>
            Release identifies {INDIA_BOUNDARY_SOURCE.sourceName} as the source, distributed via{' '}
            <a href={INDIA_BOUNDARY_SOURCE.repositoryUrl} target="_blank" rel="noreferrer">
              {INDIA_BOUNDARY_SOURCE.repositoryName}
            </a>
            {' '}(
            <a href={INDIA_BOUNDARY_SOURCE.assetUrl} target="_blank" rel="noreferrer">
              source archive
            </a>
            )
            . The repository declares{' '}
            <a href={INDIA_BOUNDARY_SOURCE.licenseUrl} target="_blank" rel="noreferrer">
              {INDIA_BOUNDARY_SOURCE.licenseName}
            </a>
            ; attribution to Survey of India and Datameet is retained.
          </p>
          <p className="india-boundary-version">
            Boundary edition year is not stated. The source archive asset was last modified on {INDIA_BOUNDARY_SOURCE.assetLastModified}.
            Four non-administrative disputed-area features in the archive are excluded. Bundled boundaries use Mapshaper 2% simplification for display, not for measurement or legal use.
            Direct Survey of India reuse terms for this third-party release were not independently confirmed.
          </p>
        </div>
        <a className="india-boundary-official-link" href={INDIA_BOUNDARY_SOURCE.sourceUrl} target="_blank" rel="noreferrer">
          Survey of India <span aria-hidden="true">↗</span>
        </a>
      </div>
    </div>
  )
}
