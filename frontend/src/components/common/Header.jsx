import { useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { Languages, Menu, Stethoscope, X } from 'lucide-react'
import { supportedLanguages, useLanguage } from '../../context/LanguageContext'
import BrandLogo from './BrandLogo'

const links = [
  { label: 'Home', to: '/' },
  { label: 'Crop Doctor', to: '/plant-health', Icon: Stethoscope },
  { label: 'Ask AGROVANTA', to: '/ask' },
  { label: 'AGROVANTA Atlas', to: '/crop-advisory' },
  { label: 'Knowledge Centre', to: '/knowledge-centre' },
  { label: 'About', to: '/about' },
]

export default function Header() {
  const [open, setOpen] = useState(false)
  const { language, setLanguage } = useLanguage()

  return (
    <header className="site-header">
      <div className="header-inner container">
        <Link className="brand" to="/" aria-label="AGROVANTA home" onClick={() => setOpen(false)}>
          <span className="brand-mark"><BrandLogo /></span>
          <span>AGROVANTA</span>
        </Link>
        <nav className={open ? 'main-nav is-open' : 'main-nav'} aria-label="Primary navigation">
          {links.map(({ label, to, Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setOpen(false)}
              className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}
            >
              <span className="nav-link-content">
                {Icon && <Icon className="nav-link-icon" size={16} strokeWidth={2.1} aria-hidden="true" />}
                {label}
              </span>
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
