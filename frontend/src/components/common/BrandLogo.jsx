export default function BrandLogo({ className = 'brand-symbol' }) {
  return (
    <img
      className={className}
      src="/agrovanta-logo.png"
      alt=""
      aria-hidden="true"
      decoding="async"
      draggable="false"
    />
  )
}
