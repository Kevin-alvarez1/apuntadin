import { useEffect, useRef, useState } from 'react'
import Mascota from '../../components/mascota/Mascota'
import { api } from '../../lib/api'
import Rueda from './Rueda'

const enviar = (ruta, method, cuerpo) =>
  api(ruta, { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo) })

export default function Materias({ t, elegir, titulo, seguirAlCrear = false }) {
  const [materias, setMaterias] = useState(null)
  const [error, setError] = useState('')
  const [accion, setAccion] = useState(null) // { tipo: 'crear' | 'color' | 'borrar', materia }
  const [texto, setTexto] = useState('')
  const [color, setColor] = useState('#c86d51')
  const dialogo = useRef(null)

  const cargar = () => api('/materias').then(setMaterias).catch(() => setError(t.error))
  useEffect(() => { cargar() }, [])
  useEffect(() => { if (accion) dialogo.current.showModal() }, [accion])

  const abrir = (nueva) => {
    setTexto(''); setError(''); setAccion(nueva)
    setColor(nueva.materia?.color ?? `#${Math.floor(Math.random() * 0xffffff).toString(16).padStart(6, '0')}`)
  }
  const cerrar = () => setAccion(null)
  const borrando = accion?.tipo === 'borrar'
  const pintando = accion?.tipo === 'color'
  const listo = pintando || (borrando ? texto === accion.materia.nombre : texto.trim() !== '')

  const confirmar = (e) => {
    e.preventDefault()
    if (!listo) return
    const peticion = borrando
      ? enviar(`/materias/${accion.materia.id}`, 'DELETE', { confirmacion: texto })
      : pintando
        ? enviar(`/materias/${accion.materia.id}`, 'PATCH', { color })
        : enviar('/materias', 'POST', { nombre: texto, color })
    peticion.then((r) => { cerrar(); if (accion.tipo === 'crear' && seguirAlCrear) elegir(r); else cargar() }).catch((err) => setError(err.message || t.error))
  }

  return (
    <main className="mx-auto max-w-xl p-4 text-center">
      <Mascota />
      <h1 className="my-4 text-2xl font-extrabold">{titulo ?? t.elige}</h1>
      <section className="rounded-3xl bg-tarjeta p-5">
        <h2 className="mb-3 text-suave">{materias?.length === 0 ? t.sinMaterias : t.disponibles}</h2>
        <div className="flex flex-wrap justify-center gap-4">
          {materias?.map((m) => (
            <span key={m.id} className="relative">
              <button className="opcion" style={{ borderColor: m.color }} onClick={() => elegir(m)}>{m.nombre}</button>
              <button className="punto" style={{ background: m.color }} aria-label={`${t.cambiarColor}: ${m.nombre}`} onClick={() => abrir({ tipo: 'color', materia: m })} />
              <button className="quitar" aria-label={`${t.borrarMateria}: ${m.nombre}`} onClick={() => abrir({ tipo: 'borrar', materia: m })}>×</button>
            </span>
          ))}
          <button className="opcion" aria-label={t.nuevaMateria} onClick={() => abrir({ tipo: 'crear' })}>+</button>
        </div>
        {!accion && error && <p role="alert" className="mt-3">{error}</p>}
      </section>

      {accion && (
        <dialog ref={dialogo} className="aviso" onClose={cerrar}>
          <form onSubmit={confirmar} className="flex flex-col gap-3">
            <h2 className="text-xl font-extrabold">{pintando ? t.cambiarColor : borrando ? t.borrarMateria : t.nuevaMateria}</h2>
            {borrando && <p>{t.avisoBorrar}</p>}
            {!pintando && (
              <label className="text-suave">
                {borrando ? <>{t.escribeNombre} <strong className="text-texto select-none">{accion.materia.nombre}</strong></> : t.nombreMateria}
                <input autoFocus value={texto} maxLength={80} onChange={(e) => setTexto(e.target.value)} />
              </label>
            )}
            {!borrando && <Rueda etiqueta={t.color} valor={color} cambiar={setColor} />}
            {error && <p role="alert">{error}</p>}
            <div className="flex justify-end gap-2">
              <button type="button" className="opcion" onClick={cerrar}>{t.cancelar}</button>
              <button className="opcion" aria-current="true" disabled={!listo}>{pintando ? t.guardar : borrando ? t.borrar : t.crear}</button>
            </div>
          </form>
        </dialog>
      )}
    </main>
  )
}