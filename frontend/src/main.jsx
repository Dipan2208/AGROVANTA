import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import './styles/variables.css'
import './styles/global.css'

const navigationEntry = window.performance?.getEntriesByType?.('navigation')?.[0]
if (navigationEntry?.type === 'reload' && window.location.pathname !== '/') {
  window.history.replaceState(null, '', '/')
}

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </React.StrictMode>,
)
