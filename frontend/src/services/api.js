const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8001'
).replace(/\/$/, '')

if (import.meta.env.DEV) {
  console.debug('[AGROVANTA] API base URL:', API_BASE_URL)
}

export async function checkHealth() {
  const response = await fetch(`${API_BASE_URL}/health`)

  if (!response.ok) {
    throw new Error('The backend or prediction model is currently unavailable.')
  }

  return response.json()
}

export async function getInferenceStats() {
  const response = await fetch(`${API_BASE_URL}/api/v1/inference/stats`)
  const payload = await response.json().catch(() => null)
  if (!response.ok) throw new Error(payload?.detail?.message || 'Evaluation statistics are unavailable.')
  return payload
}

export async function checkChatStatus() {
  const response = await fetch(`${API_BASE_URL}/api/v1/chat/status`)
  const payload = await response.json().catch(() => null)

  if (!response.ok || typeof payload?.assistant_configured !== 'boolean') {
    throw new Error('The AGROVANTA chat status could not be checked.')
  }

  return payload
}

export async function translateAgrovanta(text, sourceLanguage, targetLanguage) {
  let response
  try {
    response = await fetch(`${API_BASE_URL}/api/v1/translate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text,
        source_language: sourceLanguage,
        target_language: targetLanguage,
      }),
    })
  } catch {
    throw new Error('Could not connect to the AGROVANTA translation service.')
  }

  const payload = await response.json().catch(() => null)
  if (!response.ok) {
    throw new Error(
      payload?.detail?.message ||
      'Translation is temporarily unavailable. Your original text is unchanged.'
    )
  }
  if (typeof payload?.translated_text !== 'string' || !payload.translated_text.trim()) {
    throw new Error('The translation service returned no translated text.')
  }
  return payload
}

export async function analyzeCropDoctor({
  file,
  question,
  answerLanguage,
  candidateLabels,
  fieldContext,
}) {
  const formData = new FormData()
  if (file) formData.append('image', file)
  formData.append('question', question || '')
  formData.append('answer_language', answerLanguage)
  formData.append('candidate_labels', candidateLabels || '')
  formData.append('field_context', fieldContext || '')

  let response
  try {
    response = await fetch(`${API_BASE_URL}/api/v1/crop-doctor/analyze`, {
      method: 'POST',
      body: formData,
    })
  } catch {
    throw new Error('Could not connect to the AGROVANTA Crop Doctor service.')
  }

  const payload = await response.json().catch(() => null)
  if (!response.ok) {
    throw new Error(
      payload?.detail?.message ||
      'The multimodal plant response is temporarily unavailable.'
    )
  }
  return payload
}

export async function predictPlantImage(file) {
  const formData = new FormData()
  formData.append('image', file)

  let response

  try {
    response = await fetch(`${API_BASE_URL}/api/v1/predict`, {
      method: 'POST',
      body: formData,
    })
  } catch {
    throw new Error('Could not connect to the AGROVANTA backend.')
  }

  const payload = await response.json().catch(() => null)

  if (!response.ok) {
    throw new Error(
      payload?.detail?.message ||
      'The image could not be analysed. Please try again.'
    )
  }

  return payload
}

export async function askAgrovanta({
  question,
  original_question,
  answer_language,
  crop,
  state,
  district,
  season,
  conversation_history = [],
  onToken,
  signal,
}) {
  let response

  try {
    response = await fetch(`${API_BASE_URL}/api/v1/chat/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      signal,
      body: JSON.stringify({
        question,
        original_question,
        language: answer_language,
        crop,
        state,
        district,
        season,
        conversation_history,
      }),
    })
  } catch (err) {
    if (err?.name === 'AbortError') throw err
    throw new Error('Could not connect to the AGROVANTA AI service.')
  }

  if (!response.ok) {
    const payload = await response.json().catch(() => null)
    throw new Error(
      payload?.detail?.message ||
      'AGROVANTA could not process your question. Please try again.'
    )
  }

  if (!response.body) {
    throw new Error('The chat response could not be streamed by this browser.')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let completedResponse = null

  function processEvent(frame) {
    const lines = frame.split(/\r?\n/)
    const eventName = lines.find((line) => line.startsWith('event:'))?.slice(6).trim()
    const data = lines
      .filter((line) => line.startsWith('data:'))
      .map((line) => line.slice(5).trim())
      .join('\n')
    if (!eventName || !data) return

    const eventPayload = JSON.parse(data)
    if (eventName === 'token') onToken?.(eventPayload.text || '')
    if (eventName === 'complete') completedResponse = eventPayload
    if (eventName === 'error') {
      throw new Error(eventPayload.message || 'AGROVANTA could not complete this response.')
    }
  }

  try {
    while (true) {
      const { value, done } = await reader.read()
      buffer += decoder.decode(value || new Uint8Array(), { stream: !done })
      let separator
      while ((separator = buffer.search(/\r?\n\r?\n/)) !== -1) {
        const frame = buffer.slice(0, separator)
        const delimiter = buffer.slice(separator).match(/^\r?\n\r?\n/)[0]
        buffer = buffer.slice(separator + delimiter.length)
        processEvent(frame)
      }
      if (done) break
    }
    if (buffer.trim()) processEvent(buffer)
  } catch (error) {
    await reader.cancel().catch(() => {})
    throw error
  }

  if (!completedResponse) {
    throw new Error('The chat connection ended before a response was complete.')
  }

  return completedResponse
}
