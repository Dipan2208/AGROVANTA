import { useEffect } from 'react'
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import { useLocation, useOutlet } from 'react-router-dom'
import Header from '../common/Header'
import Footer from '../common/Footer'
import { LanguageProvider } from '../../context/LanguageContext'

export default function MainLayout() {
  const location = useLocation()
  const outlet = useOutlet()
  const reduceMotion = useReducedMotion()
  const isAssistantRoute = location.pathname === '/ask'
  const isFullWorkspaceRoute = isAssistantRoute || location.pathname === '/plant-health'

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'auto' })
  }, [location.pathname])

  return (
    <LanguageProvider>
      {!isAssistantRoute && <Header />}
      <main className={isAssistantRoute ? 'assistant-route-main' : undefined}>
        <AnimatePresence mode="wait" initial={false}>
          <motion.div
            className={isAssistantRoute ? 'assistant-route-motion' : undefined}
            key={location.pathname}
            initial={reduceMotion ? false : { opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={reduceMotion ? undefined : { opacity: 0, y: -6 }}
            transition={{ duration: reduceMotion ? 0 : 0.3, ease: 'easeOut' }}
          >
            {outlet}
          </motion.div>
        </AnimatePresence>
      </main>
      {!isFullWorkspaceRoute && <Footer />}
    </LanguageProvider>
  )
}
