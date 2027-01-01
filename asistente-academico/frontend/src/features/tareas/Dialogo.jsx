import { useEffect, useRef, useState } from 'react'
import { colorImportancia } from './Tareas'

export default function Dialogo({ t, accion, materias, enviar, cerrar, listo }) {
  const { tipo, tarea } = accion
  const dialogo = useRef(null)
  const [datos, setDatos] = useState({
    materia_id: tarea?.materia_id ?? materias[0]?.id,
    titulo: tarea?.titulo ?? '',
    fecha_limite: tarea?.fecha_limite ?? '',
    importancia: tarea?.importancia ?? 5,
  })
  const [error, setError] = useState('')
  const borrando = tipo === 'borrar'
  const poner = (campo) => (e) => setDatos({ ...datos, [campo]: e.target.value })

  useEffect(() => { dialogo.current.showModal() }, [])

  const confirmar = (e) => {
    e.preventDefault()
    const cuerpo = { ...datos, materia_id: Number(datos.materia_id), importancia: Number(datos.importancia), fecha_limite: datos.fecha_limite || null }
    const peticion = borrando ? enviar(`/tareas/${tarea.id}`, 'DELETE')
      : tarea ? enviar(`/tareas/${tarea.id}`, 'PATCH', cuerpo) : enviar('/tareas', 'POST', cuerpo)
    peticion.then(listo).catch((err) => setError(err.message || t.error))
  }

  return (
    <dialog ref={dialogo} className="aviso" onClose={cerrar}>
      <form onSubmit={confirmar} className="flex flex-col gap-3">
        <h2 className="text-xl font-extrabold">{borrando ? t.borrarTarea : tarea ? t.editarTarea : t.nuevaTarea}</h2>
        {borrando ? <p>{tarea.titulo}</p> : (
          <>
            <label>{t.titulo}<input autoFocus required maxLength={300} value={datos.titulo} onChange={poner('titulo')} /></label>
            <label>{t.materia}
              <select className="campo" value={datos.materia_id} onChange={poner('materia_id')}>
                {materias.map((m) => <option key={m.id} value={m.id}>{m.nombre}</option>)}
              </select>
            </label>
            <label>{t.entrega}<input type="date" value={datos.fecha_limite} onChange={poner('fecha_limite')} /></label>
            <label className="flex items-center gap-3">{t.importancia}
              <input type="range" min="1" max="10" className="rango flex-1" style={{ accentColor: colorImportancia(datos.importancia) }} value={datos.importancia} onChange={poner('importancia')} />
              <span className="importancia" style={{ background: colorImportancia(datos.importancia) }}>{datos.importancia}</span>
            </label>
          </>
        )}
        {error && <p role="alert">{error}</p>}
        <div className="flex justify-end gap-2">
          <button type="button" className="opcion" onClick={cerrar}>{t.cancelar}</button>
          <button className="opcion" aria-current="true">{borrando ? t.borrar : t.guardar}</button>
        </div>
      </form>
    </dialog>
  )
}