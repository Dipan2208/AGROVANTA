import { useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { Languages, Menu, X } from 'lucide-react'
import { supportedLanguages, useLanguage } from '../../context/LanguageContext'
import FieldMark from './FieldMark'

const links = [
  ['Home', '/'],
  ['Plant Health', '/plant-health'],
  ['Farmer Assistant', '/ask'],
  ['Crop Advisory', '/crop-advisory'],
  ['Knowledge Centre', '/knowledge-centre'],
  ['About', '/about'],
]

export default function Header() {
  const [open, setOpen] = useState(false)
  const { language, setLanguage } = useLanguage()

  return (
    <header className="site-header">
      <div className="header-inner container">
        <Link className="brand" to="/" aria-label="AGROVANTA home" onClick={() => setOpen(false)}>
          <span className="brand-mark"><FieldMark /></span>
          <span>AGROVANTA</span>
        </Link>
        <nav className={open ? 'main-nav is-open' : 'main-nav'} aria-label="Primary navigation">
          {links.map(([label, to]) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setOpen(false)}
              className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}
            >
              {label}
            </NavLink>
          ))}
          <label className="header-language">
            <Languages size={16} aria-hidden="true" />
            <span className="sr-only">Preferred question language</span>
            <select
              value={language}
              onChange={(event) => setLanguage(event.target.value)}
              aria-label="Preferred question language"
            >
              {supportedLanguages.map((item) => (
                <option key={item.code} value={item.code}>{item.nativeName}</option>
              ))}
            </select>
          </label>
        </nav>
        <Link className="header-action" to="/plant-health">Analyse a Plant</Link>
        <button
          className="menu-button"
          type="button"
          aria-label={open ? 'Close navigation menu' : 'Open navigation menu'}
          aria-expanded={open}
          onClick={() => setOpen((value) => !value)}
        >
          {open ? <X /> : <Menu />}
        </button>
      </div>
    </header>
  )
}
