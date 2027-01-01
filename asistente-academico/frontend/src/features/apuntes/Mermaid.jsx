import { useEffect, useId, useState } from 'react'
import mermaid from 'mermaid'

const PAPEL = { '--fondo': '#FFFFFF', '--tarjeta': '#FFFFFF', '--texto': '#2D2824', '--texto-suave': '#6E655F', '--detalle': '#C86D51' }
export const entrecomillar = (codigo) => codigo
  .replace(/\[(?![[(/\\])([^[\]"\n]+)\]/g, '["$1"]')
  .replace(/(\w)\{(?!\{)([^{}"\n]+)\}/g, '$1{"$2"}')
  .replace(/\|([^|"\n]+)\|/g, '|"$1"|')

export default function Mermaid({ codigo, oscuro = false, claro = false, onListo }) {
  const id = 'm' + useId().replace(/\W/g, '')
  const [svg, setSvg] = useState('')
  useEffect(() => {
    const css = getComputedStyle(document.documentElement)
    const color = (nombre) => (claro ? PAPEL[nombre] : css.getPropertyValue(nombre).trim())
    mermaid.initialize({
      startOnLoad: false, securityLevel: 'strict', theme: 'base',
      flowchart: { useMaxWidth: false },
      themeVariables: {
        darkMode: oscuro, fontFamily: 'Nunito, sans-serif',
        primaryColor: color('--fondo'), primaryTextColor: color('--texto'),
        primaryBorderColor: color('--detalle'), lineColor: color('--texto-suave'),
        edgeLabelBackground: color('--tarjeta'),
      },
    })
    mermaid.render(id, entrecomillar(codigo))
      .then((r) => setSvg(r.svg))
      .catch(() => setSvg(''))
      .finally(() => onListo?.())
  }, [codigo, oscuro, claro, id, onListo])
  return svg
    ? <div className="mapa overflow-x-auto" dangerouslySetInnerHTML={{ __html: svg }} />
    : <pre className="overflow-x-auto text-sm">{codigo}</pre>
}