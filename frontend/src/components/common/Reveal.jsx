import { motion, useReducedMotion } from 'framer-motion'

export default function Reveal({ as = 'div', className, children, delay = 0 }) {
  const reduceMotion = useReducedMotion()
  const MotionElement = motion[as] || motion.div

  return (
    <MotionElement
      className={className}
      initial={reduceMotion ? false : { opacity: 0, y: 20 }}
      whileInView={reduceMotion ? undefined : { opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.14 }}
      transition={{ duration: reduceMotion ? 0 : 0.52, delay, ease: 'easeOut' }}
    >
      {children}
    </MotionElement>
  )
}
