import { useEffect, useRef } from 'react'

export default function Mascota({ tam = 140, hablando = false }) {
  const svg = useRef(null)
  useEffect(() => {
    const mirar = (e) => {
      const c = svg.current.getBoundingClientRect()
      const limitar = (v, m) => Math.max(-m, Math.min(m, v))
      svg.current.style.setProperty('--gx', `${limitar((e.clientX - c.x - c.width / 2) / 25, 7)}px`)
      svg.current.style.setProperty('--gy', `${limitar((e.clientY - c.y - c.height / 2) / 30, 5)}px`)
    }
    window.addEventListener('pointermove', mirar)
    return () => window.removeEventListener('pointermove', mirar)
  }, [])

  return (
    <svg ref={svg} className="mascota" viewBox="0 0 200 200" width={tam} height={tam} aria-hidden="true">
      <circle cx="100" cy="100" r="88" fill="#C86D51" />
      <ellipse cx="72" cy="48" rx="26" ry="13" fill="#FAF6F0" opacity=".25" transform="rotate(-30 72 48)" />
      <g stroke="#2D2824" strokeWidth="6" fill="#FAF6F0">
        <path d="M92 94q8-8 16 0M36 92l-22-8M164 92l22-8" fill="none" />
        <circle cx="64" cy="98" r="30" />
        <circle cx="136" cy="98" r="30" />
      </g>
      <g className="ojos" fill="#2D2824">
        <g className="parpadeo">
          <circle cx="64" cy="98" r="11" />
          <circle cx="136" cy="98" r="11" />
        </g>
      </g>
      {hablando
        ? <ellipse className="boca-habla" cx="100" cy="150" rx="13" ry="10" fill="#2D2824" />
        : <path d="M84 146q16 13 32 0" stroke="#2D2824" strokeWidth="6" strokeLinecap="round" fill="none" />}
    </svg>
  )
}