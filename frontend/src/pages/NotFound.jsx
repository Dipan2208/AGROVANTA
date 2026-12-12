import { Link } from 'react-router-dom'
import Reveal from '../components/common/Reveal'

export default function NotFound() {
  return (
    <Reveal as="section" className="container not-found">
      <p className="eyebrow">404</p>
      <h1>This page could not be found.</h1>
      <Link className="button primary" to="/">Return home</Link>
    </Reveal>
  )
}
