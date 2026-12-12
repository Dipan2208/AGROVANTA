import { useMemo, useState } from 'react'
import { ArrowUpRight, BadgeCheck, BookOpen, CalendarDays, Search, SlidersHorizontal, Tag } from 'lucide-react'
import Reveal from '../components/common/Reveal'

const categories = [
  'All topics',
  'Crop Management',
  'Plant Diseases',
  'Pest Management',
  'Soil Health',
  'Irrigation',
  'Agricultural Research',
  'Government Agricultural Resources',
]

const entries = [
  {
    title: 'Farmers Corner',
    category: 'Government Agricultural Resources',
    summary: 'An introduction to ICAR’s work in agricultural research, technology dissemination and farmer-facing support through its research network.',
    cropTags: [],
    sourceOrganisation: 'Indian Council of Agricultural Research (ICAR)',
    sourceUrl: 'https://icar.org.in/en/farmers-corner/introduction',
    updatedAt: null,
  },
]

export default function KnowledgeCentre() {
  const [query, setQuery] = useState('')
  const [category, setCategory] = useState('All topics')

  const filteredEntries = useMemo(() => {
    const needle = query.trim().toLowerCase()
    return entries.filter((entry) => {
      const matchesCategory = category === 'All topics' || entry.category === category
      const searchable = [
        entry.title,
        entry.category,
        entry.summary,
        entry.sourceOrganisation,
        ...entry.cropTags,
      ].join(' ').toLowerCase()
      return matchesCategory && (!needle || searchable.includes(needle))
    })
  }, [category, query])

  const hasFilters = Boolean(query.trim()) || category !== 'All topics'

  return (
    <div className="page inner-page knowledge-page">
      <Reveal as="section" className="page-hero compact knowledge-hero">
        <div className="container knowledge-hero-grid">
          <div>
            <p className="eyebrow">A GROWING LIBRARY · SOURCE-LED</p>
            <h1>Knowledge you<br />can trace back.</h1>
            <p>Browse agricultural material with clear source attribution. Only verified resources are listed; this library is being populated carefully.</p>
          </div>
          <div className="knowledge-hero-mark" aria-hidden="true">
            <BookOpen size={42} strokeWidth={1.2} />
            <span>Research<br />&amp; resources</span>
          </div>
        </div>
      </Reveal>

      <Reveal as="section" className="container knowledge-library">
        <div className="library-intro">
          <div>
            <p className="eyebrow">THE LIBRARY</p>
            <h2>Explore trusted resources.</h2>
          </div>
          <p>Each record includes its category and source organisation. Publication dates and crop tags are shown only when supported by the source.</p>
        </div>

        <div className="library-controls">
          <label className="library-search">
            <Search size={18} />
            <span className="sr-only">Search knowledge library</span>
            <input
              type="search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search title, topic or source"
            />
            {query && <button type="button" onClick={() => setQuery('')} aria-label="Clear search">Clear</button>}
          </label>
          <div className="filter-label"><SlidersHorizontal size={16} /><span>Filter by topic</span></div>
          <div className="category-filters" aria-label="Filter by category">
            {categories.map((item) => (
              <button
                type="button"
                key={item}
                className={category === item ? 'category-filter active' : 'category-filter'}
                aria-pressed={category === item}
                onClick={() => setCategory(item)}
              >
                {item}
              </button>
            ))}
          </div>
        </div>

        <div className="library-results-heading">
          <h3>{hasFilters ? 'Search results' : 'Verified resources'}</h3>
          <span>{filteredEntries.length} {filteredEntries.length === 1 ? 'resource' : 'resources'}</span>
        </div>

        {filteredEntries.length ? (
          <div className="resource-list">
            {filteredEntries.map((entry) => (
              <article className="resource-card" key={entry.sourceUrl}>
                <div className="resource-card-icon"><BookOpen size={24} /></div>
                <div className="resource-main">
                  <div className="resource-meta">
                    <span className="resource-category">{entry.category}</span>
                    <span className="verified-label"><BadgeCheck size={15} /> Source checked</span>
                  </div>
                  <h3>{entry.title}</h3>
                  <p className="resource-summary">{entry.summary}</p>
                  <div className="resource-details">
                    <span><BadgeCheck size={15} /> {entry.sourceOrganisation}</span>
                    <span><CalendarDays size={15} /> {entry.updatedAt || 'Date not stated on source page'}</span>
                    <span><Tag size={15} /> {entry.cropTags.length ? entry.cropTags.join(', ') : 'Not crop-specific'}</span>
                  </div>
                </div>
                <a className="resource-open" href={entry.sourceUrl} target="_blank" rel="noreferrer" aria-label={`Open ${entry.title} on ${entry.sourceOrganisation}`}>
                  <span>View source</span><ArrowUpRight size={18} />
                </a>
              </article>
            ))}
          </div>
        ) : (
          <div className="library-empty" role="status">
            <div className="library-empty-icon"><Search size={24} /></div>
            <p className="eyebrow">{hasFilters ? 'NO MATCHES' : 'POPULATING THE LIBRARY'}</p>
            <h3>{hasFilters ? 'No resources found for this search.' : 'Verified resources are still being added.'}</h3>
            <p>
              {hasFilters
                ? 'Try another search term or choose a different topic. The library only shows sources that have been checked.'
                : 'We are curating material from official agricultural and research organisations. No placeholder articles or unverified links are shown.'}
            </p>
            {hasFilters && (
              <button type="button" className="text-button" onClick={() => { setQuery(''); setCategory('All topics') }}>
                Clear filters <ArrowUpRight size={15} />
              </button>
            )}
          </div>
        )}

        <div className="library-source-note">
          <BadgeCheck size={19} />
          <p><strong>How sources are handled</strong><br />A resource is shown with its original organisation and source URL. Missing dates and crop tags are stated plainly rather than inferred.</p>
        </div>
      </Reveal>
    </div>
  )
}
