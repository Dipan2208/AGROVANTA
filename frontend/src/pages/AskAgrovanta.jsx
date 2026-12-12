import { useRef, useState } from 'react'
import { ArrowRight, Check, CircleHelp, Languages, Leaf, Send, ShieldCheck } from 'lucide-react'
import { Link } from 'react-router-dom'
import { supportedLanguages, useLanguage } from '../context/LanguageContext'
import FieldMark from '../components/common/FieldMark'
import Reveal from '../components/common/Reveal'

const suggestedQuestions = [
  'My plant leaves are turning yellow. What could be the reason?',
  'How can I identify a disease in my crop?',
  'What should I consider during the flowering stage?',
  'How can I improve soil health?',
]
const MAX_QUESTION_LENGTH = 800

export default function AskAgrovanta() {
  const { language, setLanguage } = useLanguage()
  const [query, setQuery] = useState('')
  const [submittedQuestion, setSubmittedQuestion] = useState('')
  const [error, setError] = useState('')
  const composerRef = useRef(null)
  const selectedLanguage = supportedLanguages.find((item) => item.code === language)

  function chooseQuestion(question) {
    setQuery(question)
    setSubmittedQuestion('')
    setError('')
    composerRef.current?.focus()
  }

  function submitQuestion(event) {
    event.preventDefault()
    const trimmedQuestion = query.trim()

    if (!trimmedQuestion) {
      setError('Enter a question before submitting.')
      return
    }

    setError('')
    setSubmittedQuestion(trimmedQuestion)
  }

  return (
    <div className="page assistant-page">
      <Reveal as="section" className="assistant-hero">
        <div className="container assistant-hero-inner">
          <div>
            <p className="eyebrow">YOUR FARMER ASSISTANT</p>
            <h1>Namaste! Welcome to AGROVANTA.</h1>
            <p>Explore a thoughtful new way to bring crop questions, plant health and agricultural knowledge together.</p>
          </div>
          <div className="assistant-hero-mark"><FieldMark /></div>
        </div>
      </Reveal>

      <Reveal as="section" className="container assistant-workspace">
        <main className="assistant-main">
          <div className="assistant-conversation">
            <div className="assistant-welcome">
              <span className="assistant-avatar"><Leaf size={20} /></span>
              <div>
                <span className="assistant-label">AGROVANTA · RESEARCH PREVIEW</span>
                <h2>Your farming questions deserve careful answers.</h2>
                <p>Your agricultural assistant is being developed to help you understand crop problems, explore plant health and access reliable farming information.</p>
              </div>
            </div>

            <div className="suggestion-area">
              <p>What would you like help with today?</p>
              <div className="assistant-suggestions">
                {suggestedQuestions.map((question) => (
                  <button type="button" key={question} onClick={() => chooseQuestion(question)}>
                    <CircleHelp size={17} />{question}<ArrowRight size={15} />
                  </button>
                ))}
                <Link to="/plant-health" className="assistant-suggestion-link">
                  <span className="suggestion-leaf"><Leaf size={16} /></span>
                  I want to upload a picture of my plant.<ArrowRight size={15} />
                </Link>
              </div>
            </div>
          </div>

          {submittedQuestion && (
            <div className="question-retained" role="status" aria-live="polite">
              <Check size={18} />
              <div>
                <strong>Your question is still here.</strong>
                <p>“{submittedQuestion}”</p>
                <small>The response service is not connected. Nothing was sent, and no AI answer was generated.</small>
              </div>
            </div>
          )}

          <form className="assistant-composer" onSubmit={submitQuestion}>
            <label htmlFor="farmer-question">Your question</label>
            <textarea
              ref={composerRef}
              id="farmer-question"
              value={query}
              maxLength={MAX_QUESTION_LENGTH}
              onChange={(event) => {
                setQuery(event.target.value)
                setSubmittedQuestion('')
                setError('')
              }}
              placeholder="Describe what you are noticing in your crop..."
              rows={3}
              aria-describedby={error ? 'question-error question-count' : 'question-count'}
            />
            <div className="composer-footer">
              <div className="composer-tools">
                <label className="composer-language" htmlFor="assistant-language">
                  <Languages size={16} />
                  <select
                    id="assistant-language"
                    value={language}
                    onChange={(event) => setLanguage(event.target.value)}
                    aria-label="Preferred question language"
                  >
                    {supportedLanguages.map((item) => (
                      <option key={item.code} value={item.code}>{item.nativeName} · {item.name}</option>
                    ))}
                  </select>
                </label>
                <Link className="attach-link" to="/plant-health"><Leaf size={16} /> Analyse a plant image</Link>
              </div>
              <div className="composer-submit">
                <span id="question-count">{query.length}/{MAX_QUESTION_LENGTH}</span>
                <button className="button primary" type="submit"><Send size={16} /> Keep question</button>
              </div>
            </div>
            {error && <p className="assistant-error" id="question-error" role="alert">{error}</p>}
          </form>

          <p className="assistant-privacy">Your question stays in this page only. It is not uploaded, stored on a server or answered by an AI service.</p>
        </main>

        <aside className="assistant-context">
          <div className="context-heading"><ShieldCheck size={19} /><span>Built for careful guidance</span></div>
          <p>AGROVANTA brings together research directions with different levels of readiness.</p>
          <div className="context-item available">
            <span className="context-indicator" />
            <div><strong>Plant image analysis</strong><small>Available · 38 model classes</small></div>
          </div>
          <div className="context-item research">
            <span className="context-indicator" />
            <div><strong>Multilingual understanding</strong><small>Research component</small></div>
          </div>
          <div className="context-item research">
            <span className="context-indicator" />
            <div><strong>Knowledge retrieval</strong><small>Research component</small></div>
          </div>
          <div className="context-note">
            <strong>Language preference</strong>
            <p>{selectedLanguage?.nativeName} selected. The selection records your preferred question language; it does not translate the interface or generate a reply.</p>
          </div>
          <Link className="context-link" to="/about">How the research works <ArrowRight size={15} /></Link>
        </aside>
      </Reveal>
    </div>
  )
}
