import { useCallback, useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import Markdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import Mermaid from './Mermaid'

// Documento que solo existe al exportar: se dibuja fuera de la app y se imprime
export default function Imprimible({ t, titulo, datos, terminar }) {
  const [listos, setListos] = useState(0)
  const [error, setError] = useState('')
  const alDibujar = useCallback(() => setListos((n) => n + 1), [])
  const contenido = useRef(null)
  const exportando = useRef(false)

  useEffect(() => {
    if (listos < datos.mapas.length || exportando.current || error) return
    exportando.current = true
    const textoPlano = (valor) => valor.replace(/[&<>"']/g, (caracter) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
    })[caracter])
    const html = `<!doctype html><html><head><meta charset="utf-8"><title>${textoPlano(titulo)}</title>
      <style>
        @page { size: A4 portrait; margin: 15mm 14mm; }
        * { box-sizing: border-box; }
        body { color: #2D2824; font: 11pt/1.6 Nunito, sans-serif; }
        h1, h2, h3 { line-height: 1.25; break-after: avoid; }
        h1 { font-size: 20pt; } h2 { font-size: 16pt; margin-top: 1.5em; }
        h3 { font-size: 13pt; }
        p, li { orphans: 3; widows: 3; }
        ul, ol { padding-left: 1.5em; }
        .mapa { break-inside: avoid; margin: 1rem 0; }
        .mapa svg { display: block; max-width: 100%; max-height: 250mm; height: auto; margin: 0 auto; }
      </style></head><body><main class="imprimible apuntes">${contenido.current.innerHTML}</main></body></html>`

    fetch('/api/exportar/pdf', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ html }),
    })
      .then(async (respuesta) => {
        if (!respuesta.ok) throw new Error('No se pudo crear el PDF.')
        const archivo = URL.createObjectURL(await respuesta.blob())
        const enlace = document.createElement('a')
        enlace.href = archivo
        enlace.download = `${titulo.replace(/[\\/:*?"<>|]/g, '-')}.pdf`
        enlace.click()
        URL.revokeObjectURL(archivo)
        terminar()
      })
      .catch((fallo) => {
        setError(fallo.message)
      })
  }, [listos, datos.mapas.length, terminar, titulo, error])

  return createPortal(
    <>
      <div className="imprimible apuntes" ref={contenido}>
        <h1>{titulo}</h1>
        <Markdown remarkPlugins={[remarkGfm]}>{datos.markdown}</Markdown>
        {datos.mapas.length > 0 && <h2>{t.mapas}</h2>}
        {datos.mapas.map((m, i) => <Mermaid key={i} codigo={m} claro onListo={alDibujar} />)}
        {datos.notas.length > 0 && <h2>{t.notas}</h2>}
        <ul>{datos.notas.map((n) => <li key={n.id}>{n.texto}</li>)}</ul>
      </div>
      {error && (
        <div role="alert" className="fixed inset-x-4 bottom-4 z-50 mx-auto max-w-lg rounded-lg bg-white p-4 text-stone-900 shadow-xl">
          <p>{error}</p>
          <button className="opcion mt-2" onClick={terminar}>Cerrar</button>
        </div>
      )}
    </>,
    document.body,
  )
}