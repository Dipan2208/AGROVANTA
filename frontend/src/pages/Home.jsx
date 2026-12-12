import { lazy, Suspense } from 'react'
import { motion, useReducedMotion } from 'framer-motion'
import { ArrowRight, BookOpen, BrainCircuit, Image, Languages, Leaf, Search, ShieldCheck } from 'lucide-react'
import { Link } from 'react-router-dom'
import FieldMark from '../components/common/FieldMark'

const FieldLeafScene = lazy(() => import('../components/home/FieldLeafScene'))

const photo = (id, width = 1400) => `https://images.unsplash.com/${id}?auto=format&fit=crop&w=${width}&q=88`
const languageNames = [
  ['English', 'EN'],
  ['বাংলা', 'BN'],
  ['हिन्दी', 'HI'],
  ['తెలుగు', 'TE'],
  ['தமிழ்', 'TA'],
  ['ਪੰਜਾਬੀ', 'PA'],
]

const revealProps = (reduceMotion, delay = 0) => reduceMotion
  ? {}
  : {
      initial: { opacity: 0, y: 22 },
      whileInView: { opacity: 1, y: 0 },
      viewport: { once: true, amount: 0.18 },
      transition: { duration: 0.55, delay, ease: 'easeOut' },
    }

export default function Home() {
  const reduceMotion = useReducedMotion()

  return (
    <div className="home-page">
      <section className="home-hero">
        <div className="container home-hero-grid">
          <div className="home-hero-copy">
            <motion.p
              className="eyebrow"
              initial={reduceMotion ? false : { opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: reduceMotion ? 0 : 0.45 }}
            >
              INTELLIGENCE FOR BETTER FARMING
            </motion.p>
            <motion.h1
              initial={reduceMotion ? false : { opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: reduceMotion ? 0 : 0.6, delay: reduceMotion ? 0 : 0.08 }}
            >
              Smarter insights. Healthier crops. <em>Stronger farming.</em>
            </motion.h1>
            <motion.p
              className="home-hero-lead"
              initial={reduceMotion ? false : { opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: reduceMotion ? 0 : 0.55, delay: reduceMotion ? 0 : 0.16 }}
            >
              AGROVANTA is a research-led agricultural platform combining working plant image analysis
              with research into multilingual assistance and source-grounded crop information.
            </motion.p>
            <div className="home-hero-actions">
              <Link className="button primary" to="/plant-health">Analyse Plant Health <ArrowRight size={17} /></Link>
              <Link className="home-secondary-link" to="/about">Explore AGROVANTA <ArrowRight size={16} /></Link>
            </div>
            <p className="home-hero-caption"><ShieldCheck size={15} /> Designed to make agricultural knowledge more accessible.</p>
          </div>

          <motion.div
            className="home-hero-visual"
            initial={reduceMotion ? false : { opacity: 0, scale: 0.97 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: reduceMotion ? 0 : 0.75, delay: reduceMotion ? 0 : 0.1 }}
          >
            <img
              className="home-hero-photo"
              src={photo('photo-1500937386664-56d1dfef3854', 1600)}
              alt="A farmer working among tall grain crops"
              fetchPriority="high"
            />
            <div className="home-visual-shade" />
            <div className="botanical-scene"><Suspense fallback={null}><FieldLeafScene /></Suspense></div>
            <div className="assistant-preview">
              <div className="preview-topline">
                <span className="preview-brand-mark"><FieldMark /></span>
                <div><strong>Plant Health Analysis</strong><small>Image-based screening</small></div>
                <span className="preview-menu-dots" aria-hidden="true">01</span>
              </div>
              <div className="preview-content">
                <span className="preview-label">START WITH A CLEAR CROP PHOTO</span>
                <p>Review model candidate labels and uncertainty notes for an uploaded plant image.</p>
                <div className="preview-language"><ShieldCheck size={15} /><span>Experimental result · not a diagnosis</span></div>
                <Link to="/plant-health" className="preview-action">Start an analysis <ArrowRight size={15} /></Link>
              </div>
              <div className="preview-footnote">Available now · image analysis only</div>
            </div>
            <div className="hero-image-caption"><span /> FIELD RESEARCH · INDIA</div>
          </motion.div>
        </div>
      </section>

      <motion.section className="language-band" {...revealProps(reduceMotion)}>
        <div className="container language-band-inner">
          <div className="language-band-copy">
            <p className="eyebrow">DESIGNED FOR MORE VOICES</p>
            <h2>Agricultural knowledge should speak your language.</h2>
          </div>
          <div className="language-band-list" aria-label="Planned language interaction">
            {languageNames.map(([name, code]) => (
              <span className="language-chip" key={code}><small>{code}</small>{name}</span>
            ))}
            <p>Language preference can be selected in the Farmer Assistant; automated multilingual replies are a research direction.</p>
          </div>
        </div>
      </motion.section>

      <motion.section className="home-intro section" {...revealProps(reduceMotion)}>
        <div className="container home-intro-grid">
          <div className="home-intro-image">
            <img
              src={photo('photo-1464226184884-fa280b87c399')}
              alt="Freshly harvested gourds, cucumbers, carrots and peppers"
              loading="lazy"
            />
            <span className="image-index">AGROVANTA / 01</span>
          </div>
          <div className="home-intro-copy">
            <p className="eyebrow">A RESEARCH-LED APPROACH</p>
            <h2>One platform. Multiple ways to support better farming.</h2>
            <p>
              Farmers often need to interpret visible crop symptoms while also finding information they
              can understand and trust. AGROVANTA investigates how visual plant analysis, language
              understanding and agricultural references can work together—without treating a model
              result as a diagnosis.
            </p>
            <Link className="home-secondary-link" to="/about">Explore the research <ArrowRight size={16} /></Link>
          </div>
        </div>
      </motion.section>

      <section className="home-features">
        <div className="container">
          <motion.div className="home-section-heading" {...revealProps(reduceMotion)}>
            <div><p className="eyebrow">THE AGROVANTA PLATFORM</p><h2>Research with a practical purpose.</h2></div>
            <p>Some tools are available now. Other components remain active research goals, not promised features.</p>
          </motion.div>

          <div className="feature-showcase">
            <motion.article className="feature-assistant" {...revealProps(reduceMotion)}>
              <div className="feature-assistant-image">
                <img src={photo('photo-1500382017468-9049fed747ef')} alt="Wide green fields under a soft sky" loading="lazy" />
                <span className="image-index">01 / CONVERSATIONAL AGRICULTURE</span>
              </div>
              <div className="feature-assistant-copy">
                <span className="feature-index">01</span>
                <Languages size={25} />
                <p className="eyebrow">FARMER ASSISTANT</p>
                <h3>A more natural way to ask.</h3>
                <p>Explore the planned multilingual question experience. The interface accepts a question, but the AI response service is not connected and will not produce an answer.</p>
                <Link to="/ask">Explore the assistant <ArrowRight size={16} /></Link>
              </div>
            </motion.article>

            <motion.article className="feature-health" {...revealProps(reduceMotion, 0.06)}>
              <div className="feature-health-copy">
                <span className="feature-index">02</span>
                <Image size={25} />
                <p className="eyebrow">AVAILABLE NOW</p>
                <h3>Plant health intelligence.</h3>
                <p>Upload an image to review the model's leading class candidates, scores and uncertainty notice.</p>
                <Link to="/plant-health">Analyse a plant <ArrowRight size={16} /></Link>
              </div>
              <div className="feature-health-image">
                <img
                  src="https://images.pexels.com/photos/2933243/pexels-photo-2933243.jpeg?auto=compress&cs=tinysrgb&w=1400"
                  alt="A tractor working in a harvested field"
                  loading="lazy"
                />
              </div>
            </motion.article>
          </div>

          <div className="supporting-features">
            <motion.article {...revealProps(reduceMotion)}>
              <span className="feature-index">03</span><BookOpen size={24} />
              <p className="eyebrow">CROP ADVISORY</p>
              <h3>Crop information with its source attached.</h3>
              <p>Browse crop profiles and clearly separated source-reviewed information. Crop-specific advice appears only when verified.</p>
              <Link to="/crop-advisory">Explore crop information <ArrowRight size={15} /></Link>
            </motion.article>
            <motion.article {...revealProps(reduceMotion, 0.06)}>
              <span className="feature-index">04</span><Search size={24} />
              <p className="eyebrow">KNOWLEDGE CENTRE</p>
              <h3>Find resources you can trace.</h3>
              <p>Search a curated collection of agricultural references with organisation and original source links.</p>
              <Link to="/knowledge-centre">Browse the library <ArrowRight size={15} /></Link>
            </motion.article>
          </div>
        </div>
      </section>

      <motion.section className="home-process" {...revealProps(reduceMotion)}>
        <div className="container">
          <div className="home-section-heading">
            <div><p className="eyebrow">HOW AGROVANTA IS DESIGNED</p><h2>Four steps toward more useful assistance.</h2></div>
            <p>The image-analysis path is implemented. Language understanding, retrieval and contextual responses are proposed research components.</p>
          </div>
          <div className="process-grid">
            <article><span>01</span><div className="process-icon"><Languages /></div><h3>Ask</h3><p>A farmer describes a crop concern or chooses the available plant-image analysis.</p><small>Interface available</small></article>
            <article><span>02</span><div className="process-icon"><BrainCircuit /></div><h3>Understand</h3><p>Language, agricultural intent and relevant crop details are planned processing steps.</p><small>Research component</small></article>
            <article><span>03</span><div className="process-icon"><BookOpen /></div><h3>Retrieve</h3><p>Relevant information should be grounded in agricultural sources, with references.</p><small>Research component</small></article>
            <article><span>04</span><div className="process-icon"><ShieldCheck /></div><h3>Assist</h3><p>Future responses should communicate uncertainty and avoid unsupported certainty.</p><small>Research direction</small></article>
          </div>
        </div>
      </motion.section>

      <motion.section className="responsible-section" {...revealProps(reduceMotion)}>
        <div className="container responsible-inner">
          <div className="responsible-heading">
            <span className="responsible-emblem"><ShieldCheck size={29} /></span>
            <p className="eyebrow">RESPONSIBLE BY DESIGN</p>
            <h2>Useful technology knows the limits of its evidence.</h2>
            <p>Plant image analysis offers candidate matches—not a confirmed agricultural diagnosis.</p>
            <Link to="/about">Read about the research limits <ArrowRight size={15} /></Link>
          </div>
          <div className="responsible-points">
            <article><span>01</span><div><h3>Experimental image analysis</h3><p>Current model results reflect its training and evaluation data; field conditions may differ.</p></div></article>
            <article><span>02</span><div><h3>Uncalibrated model scores</h3><p>Scores are not calibrated probabilities. The backend abstains from confirming a diagnosis.</p></div></article>
            <article><span>03</span><div><h3>Evidence before advice</h3><p>Reliable agricultural information requires verified sources and appropriate local context.</p></div></article>
            <article><span>04</span><div><h3>People remain essential</h3><p>Consult agricultural experts or local extension services for field-specific decisions.</p></div></article>
          </div>
        </div>
      </motion.section>

      <section className="home-final-cta">
        <div className="container home-final-cta-inner">
          <div><p className="eyebrow">AGROVANTA · AGRICULTURAL RESEARCH</p><h2>Better farming begins with better information.</h2></div>
          <div className="home-final-actions">
            <Link className="button light" to="/ask">Ask AGROVANTA <ArrowRight size={16} /></Link>
            <Link className="home-light-link" to="/plant-health">Explore Plant Health</Link>
          </div>
        </div>
      </section>
    </div>
  )
}
