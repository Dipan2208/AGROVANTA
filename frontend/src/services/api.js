const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')

export async function checkHealth() {
  const response = await fetch(`${API_BASE_URL}/health`)
  if (!response.ok) {
    throw new Error('The backend is running, but the prediction model is currently unavailable.')
  }
  return response.json()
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
    throw new Error('Could not connect to the AGROVANTA backend. Check that it is running at http://127.0.0.1:8000.')
  }

  const payload = await response.json().catch(() => null)
  if (!response.ok) {
    const message = payload?.detail?.message
    throw new Error(message || 'The image could not be analysed. Please try again.')
  }
  return payload
}
