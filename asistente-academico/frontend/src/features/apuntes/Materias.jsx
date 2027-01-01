import { useEffect, useRef, useState } from 'react'
import Mascota from '../../components/mascota/Mascota'
import { api } from '../../lib/api'

const enviar = (ruta, method, cuerpo) =>
  api(ruta, { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo) })

export default function Materias({ t, elegir, seguirAlCrear = false, titulo }) {
  const [materias, setMaterias] = useState(null)
  const [error, setError] = useState('')
  const [accion, setAccion] = useState(null)
  const [texto, setTexto] = useState('')
  const dialogo = useRef(null)

  const cargar = () => api('/materias').then(setMaterias).catch(() => setError(t.error))
  useEffect(() => { cargar() }, [])
  useEffect(() => { if (accion) dialogo.current.showModal() }, [accion])

  const abrir = (nueva) => { setTexto(''); setError(''); setAccion(nueva) }
  const cerrar = () => setAccion(null)
  const borrando = accion?.tipo === 'borrar'
  const listo = borrando ? texto === accion.materia.nombre : texto.trim() !== ''

  const confirmar = (e) => {
    e.preventDefault()
    if (!listo) return
    const peticion = borrando
      ? enviar(`/materias/${accion.materia.id}`, 'DELETE', { confirmacion: texto })
      : enviar('/materias', 'POST', { nombre: texto.trim() })

    peticion
      .then((r) => {
        cerrar()
        if (!borrando && seguirAlCrear) {
          elegir(r)
        } else {
          cargar()
        }
      })
      .catch((e) => setError(e.estado === 409 ? e.message : t.error))
  }

  return (
    <main className="mx-auto max-w-xl p-4 text-center">
      <Mascota />
      <h1 className="my-4 text-2xl font-extrabold">{titulo || t.elige}</h1>
      <section className="rounded-3xl bg-tarjeta p-5">
        <h2 className="mb-3 text-suave">{materias?.length === 0 ? t.sinMaterias : t.disponibles}</h2>
        <div className="flex flex-wrap justify-center gap-4">
          {materias?.map((m) => (
            <span key={m.id} className="relative">
              <button className="opcion" onClick={() => elegir(m)}>{m.nombre}</button>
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
            <h2 className="text-xl font-extrabold">{borrando ? t.borrarMateria : t.nuevaMateria}</h2>
            {borrando && <p>{t.avisoBorrar}</p>}
            <label className="text-suave">
              {borrando ? <>{t.escribeNombre} <strong className="text-texto select-none">{accion.materia.nombre}</strong></> : t.nombreMateria}
              <input autoFocus value={texto} maxLength={80} onChange={(e) => setTexto(e.target.value)} />
            </label>
            {error && <p role="alert">{error}</p>}
            <div className="flex justify-end gap-2">
              <button type="button" className="opcion" onClick={cerrar}>{t.cancelar}</button>
              <button className="opcion" aria-current="true" disabled={!listo}>{borrando ? t.borrar : t.crear}</button>
            </div>
          </form>
        </dialog>
      )}
    </main>
  )
}