import { useEffect, useRef, useState } from 'react'
import Mascota from '../../components/mascota/Mascota'
import { api } from '../../lib/api'
import Grabar from './Grabar'
const json = (cuerpo) => ({ method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo) })

export default function Envio({ t, modo, materia, clase, verApuntes }) {
  const [archivo, setArchivo] = useState(null)
  const [url, setUrl] = useState('')
  const [estado, setEstado] = useState(null)
  const [error, setError] = useState('')
  const [trabajo, setTrabajo] = useState(null)
  const claseId = useRef(clase.id) // una clase nueva se crea al enviar, y solo una vez
  const ocupado = estado && !['lista', 'error'].includes(estado)

  const enviar = async (e) => {
    e.preventDefault()
    setError('')
    setEstado('subiendo')
    try {
      claseId.current ??= (await api(`/materias/${materia.id}/clases`, json({}))).id
      let r
      if (url.trim()) r = await api(`/clases/${claseId.current}/enlace`, json({ url: url.trim() }))
      else {
        const datos = new FormData()
        datos.append('archivo', archivo)
        r = await api(`/clases/${claseId.current}/importar`, { method: 'POST', body: datos })
      }
      setEstado('en_cola')
      setTrabajo(r.trabajo_id)
    } catch (err) {
      setEstado('error')
      setError(err.message)
    }
  }

  useEffect(() => {
    if (!trabajo || !ocupado) return
    const reloj = setInterval(async () => {
      try {
        const w = await api(`/trabajos/${trabajo}`)
        if (w.estado === 'listo') setEstado('lista')
        else if (w.estado === 'error') { setEstado('error'); setError(w.error) }
        else {
          const c = (await api(`/materias/${materia.id}/clases`)).find((x) => x.id === claseId.current)
          if (c && c.estado in t.estados && !['lista', 'error'].includes(c.estado)) setEstado(c.estado)
        }
      } catch { /* se vuelve a intentar en la siguiente vuelta */ }
    }, 2000)
    return () => clearInterval(reloj)
  }, [trabajo, ocupado])
  const obtenerClase = async () => (claseId.current ??= (await api(`/materias/${materia.id}/clases`, json({}))).id)
  const alGrabar = (id) => { setError(''); setEstado('en_cola'); setTrabajo(id) }
  const reintentar = () =>
    api(`/trabajos/${trabajo}/reintentar`, { method: 'POST' })
      .then(() => { setError(''); setEstado('en_cola') })
      .catch((err) => setError(err.message))

  return (
    <main className="mx-auto max-w-xl p-4 text-center">
      <Mascota hablando={ocupado} />
      <h1 className="my-4 text-2xl font-extrabold">{materia.nombre} · {clase.numero ? `${t.claseN} ${clase.numero}` : t.claseNueva}</h1>
      <form onSubmit={enviar} className="flex flex-col gap-4 rounded-3xl bg-tarjeta p-5 text-left">
        {modo === 'grabar' ? (!trabajo && <Grabar t={t} obtenerClase={obtenerClase} claseId={claseId} alTerminar={alGrabar} />) : (
          <>
            <label>{t.archivo}
              <input type="file" className="campo" accept=".pdf,.txt,.md,.mp3,.wav,.m4a,.ogg,.mp4,.mkv,.webm"
                onChange={(e) => setArchivo(e.target.files[0] ?? null)} />
            </label>
            <label>{t.oEnlace}
              <input type="url" className="campo" value={url} placeholder="https://" onChange={(e) => setUrl(e.target.value)} />
            </label>
            <button className="opcion" aria-current="true" disabled={ocupado || estado === 'lista' || !(archivo || url.trim())}>{t.procesar}</button>
          </>
        )}
        {estado && <p role="status" className="text-center font-bold">{t.estados[estado]} {error}</p>}
        {estado === 'error' && trabajo && <button type="button" className="opcion" onClick={reintentar}>{t.reintentar}</button>}
        {estado === 'lista' && <button type="button" className="opcion" onClick={() => verApuntes(materia, claseId.current)}>{t.ver}</button>}
      </form>
    </main>
  )
}