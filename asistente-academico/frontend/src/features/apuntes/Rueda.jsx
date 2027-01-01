import { useState } from 'react'

const aHex = (h, s, v) => {
  const canal = (n) => {
    const k = (n + h / 60) % 6
    return Math.round(255 * v * (1 - s * Math.max(0, Math.min(k, 4 - k, 1)))).toString(16).padStart(2, '0')
  }
  return `#${canal(5)}${canal(3)}${canal(1)}`
}

const aHsv = (hex) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
  const v = Math.max(r, g, b)
  const d = v - Math.min(r, g, b)
  const h = !d ? 0 : v === r ? ((g - b) / d + 6) % 6 : v === g ? (b - r) / d + 2 : (r - g) / d + 4
  return [h * 60, v ? d / v : 0, v]
}

export default function Rueda({ etiqueta, valor, cambiar }) {
  const [[h, s, v], setHsv] = useState(() => aHsv(valor))
  const poner = (nh, ns, nv) => { setHsv([nh, ns, nv]); cambiar(aHex(nh, ns, nv)) }

  const tocar = (e) => {
    if (e.type === 'pointermove' && !e.buttons) return
    e.currentTarget.setPointerCapture(e.pointerId)
    const c = e.currentTarget.getBoundingClientRect()
    const x = e.clientX - c.x - c.width / 2
    const y = e.clientY - c.y - c.height / 2
    poner((Math.atan2(y, x) * 180 / Math.PI + 360) % 360, Math.min(1, Math.hypot(x, y) / (c.width / 2)), v)
  }
  const rad = h * Math.PI / 180

  return (
    <fieldset className="flex flex-col items-center gap-2">
      <legend className="text-suave">{etiqueta}</legend>
      <div className="rueda" style={{ filter: `brightness(${v})` }} onPointerDown={tocar} onPointerMove={tocar}>
        <span style={{ left: `${50 + 50 * s * Math.cos(rad)}%`, top: `${50 + 50 * s * Math.sin(rad)}%` }} />
      </div>
      <input type="range" min="0.35" max="1" step="0.01" value={v} aria-label="brillo" onChange={(e) => poner(h, s, Number(e.target.value))} />
      {/* también sirve para elegir con teclado */}
      <input type="color" value={valor} aria-label={etiqueta} onChange={(e) => { setHsv(aHsv(e.target.value)); cambiar(e.target.value) }} />
    </fieldset>
  )
}