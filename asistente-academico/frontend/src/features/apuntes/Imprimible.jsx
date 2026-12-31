import { useCallback, useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import Markdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import Mermaid from './Mermaid'

// Documento que solo existe al exportar: se dibuja fuera de la app y se imprime
export default function Imprimible({ t, titulo, datos, terminar }) {
  const [listos, setListos] = useState(0)
  const alDibujar = useCallback(() => setListos((n) => n + 1), [])

  useEffect(() => {
    if (listos < datos.mapas.length) return
    const anterior = document.title
    document.title = titulo // nombre sugerido del PDF
    const espera = setTimeout(() => { window.print(); terminar() }, 100)
    return () => { clearTimeout(espera); document.title = anterior }
  }, [listos])

  return createPortal(
    <div className="imprimible apuntes">
      <h1>{titulo}</h1>
      <Markdown remarkPlugins={[remarkGfm]}>{datos.markdown}</Markdown>
      {datos.mapas.length > 0 && <h2>{t.mapas}</h2>}
      {datos.mapas.map((m, i) => <Mermaid key={i} codigo={m} claro onListo={alDibujar} />)}
      {datos.notas.length > 0 && <h2>{t.notas}</h2>}
      <ul>{datos.notas.map((n) => <li key={n.id}>{n.texto}</li>)}</ul>
    </div>,
    document.body,
  )
}