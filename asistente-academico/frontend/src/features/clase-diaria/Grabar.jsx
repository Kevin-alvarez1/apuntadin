import { useEffect, useRef, useState } from 'react'
import { api } from '../../lib/api'

const reloj = (s = 0) => [s / 3600, (s / 60) % 60, s % 60].map((n) => String(Math.floor(n)).padStart(2, '0')).join(':')

export default function Grabar({ t, obtenerClase, claseId, alTerminar }) {
  const [datos, setDatos] = useState(null)
  const [microfono, setMicrofono] = useState(false)
  const [error, setError] = useState('')
  const [mostrarRegistro, setMostrarRegistro] = useState(false)
  const mia = useRef(false) // evita tomar el resultado de una grabación anterior

  const sesion = datos?.sesion
  const activa = sesion && ['pedida', 'grabando', 'deteniendo'].includes(sesion.estado)
  const esta = sesion && sesion.clase_id === claseId.current

  useEffect(() => {
    const consultar = () => api('/grabacion').then(setDatos).catch(() => setDatos(null))
    consultar()
    const id = setInterval(consultar, 1000)
    return () => clearInterval(id)
  }, [])

  useEffect(() => {
    if (!esta) return
    if (activa) mia.current = true
    else if (mia.current) {
      mia.current = false
      if (sesion.estado === 'enviada') alTerminar(sesion.trabajo_id)
      else setError(sesion.error)
    }
  }, [sesion?.estado])

  const iniciar = async () => {
    setError('')
    try {
      const id = await obtenerClase()
      const nueva = await api(`/clases/${id}/grabacion`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ microfono }) })
      mia.current = true
      setDatos({ conectado: true, sesion: nueva })
    } catch (err) {
      setError(err.message)
    }
  }
  const detener = () => api('/grabacion', { method: 'DELETE' }).then(setDatos).catch((err) => setError(err.message))
  const abrirGrabador = () => {
    setMostrarRegistro(false)
    window.setTimeout(() => setMostrarRegistro(true), 1500)
  }

  return (
    <div className="flex flex-col gap-3 text-center">
       {!datos?.conectado && (
        <div className="flex flex-col gap-2 rounded-2xl bg-fondo p-3">
          <a className="opcion" href="apuntadin://grabador" target="_blank" rel="noreferrer" onClick={abrirGrabador}>{t.abrirGrabador}</a>
          {mostrarRegistro && <p role="status">{t.registroGrabador}<code className="block break-all">.\grabador\.venv\Scripts\python.exe grabador\grabar.py --registrar</code></p>}
        </div>
      )}
      {activa ? (
        <>
          {!esta && <p>{t.otraGrabacion}</p>}
          <p className="text-3xl font-extrabold" role="status">
            {sesion.estado === 'pedida' ? t.iniciando : sesion.estado === 'deteniendo' ? t.deteniendo : `● ${t.grabando} ${reloj(sesion.segundos)}`}
          </p>
          <meter className="w-full" min="0" max="1" value={sesion.nivel ?? 0} />
          <button type="button" className="opcion" aria-current="true" disabled={sesion.estado === 'deteniendo'} onClick={detener}>{t.detener}</button>
        </>
      ) : (
        <>
          <label><input type="checkbox" checked={microfono} onChange={(e) => setMicrofono(e.target.checked)} /> {t.conMic}</label>
          <button type="button" className="opcion" aria-current="true" disabled={!datos?.conectado} onClick={iniciar}>{t.iniciarGrabacion}</button>
        </>
      )}
      {error && <p role="alert">{error}</p>}
    </div>
  )
}