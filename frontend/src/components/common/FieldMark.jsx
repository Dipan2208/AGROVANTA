export default function FieldMark({ className = 'field-mark' }) {
  return (
    <svg
      className={className}
      viewBox="0 0 48 48"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <path
        d="M7 39C14 35 17 25 20 17C22 11 25 7 29 8C35 9 38 23 42 37"
        stroke="currentColor"
        strokeWidth="3.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M16 28C22 25 29 24 35 26"
        stroke="var(--color-secondary)"
        strokeWidth="3.3"
        strokeLinecap="round"
      />
      <path
        d="M9 41C16 44 24 42 30 39"
        stroke="var(--color-accent)"
        strokeWidth="2.6"
        strokeLinecap="round"
      />
    </svg>
  )
}
