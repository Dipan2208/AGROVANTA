import { Link } from 'react-router-dom'
import FieldMark from './FieldMark'

export default function Footer() {
  return (
    <footer className="site-footer">
      <div className="container footer-grid">
        <div>
          <Link className="brand footer-brand" to="/">
            <span className="brand-mark"><FieldMark /></span>
            <span>AGROVANTA</span>
          </Link>
          <p>An agricultural technology research platform for plant image analysis and source-attributed crop information.</p>
        </div>
        <div>
          <h3>Platform</h3>
          <Link to="/">Home</Link>
          <Link to="/ask">Farmer Assistant</Link>
          <Link to="/plant-health">Plant Health</Link>
          <Link to="/crop-advisory">Crop Advisory</Link>
          <Link to="/knowledge-centre">Knowledge Centre</Link>
        </div>
        <div>
          <h3>Research</h3>
          <Link to="/about">About AGROVANTA</Link>
          <a href="https://github.com/Dipan2208/AGROVANTA" target="_blank" rel="noreferrer">Project repository</a>
          <p>Deep learning<br />Agricultural technology research</p>
        </div>
      </div>
      <div className="container footer-bottom">
        <p>© {new Date().getFullYear()} AGROVANTA. Research prototype.</p>
        <p className="footer-disclaimer">Experimental image scores are not a diagnosis. Consult qualified agricultural experts and authoritative sources for field decisions.</p>
      </div>
    </footer>
  )
}
