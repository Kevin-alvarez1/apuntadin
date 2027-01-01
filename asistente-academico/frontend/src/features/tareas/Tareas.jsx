import { useEffect, useState } from 'react'
import Mascota from '../../components/mascota/Mascota'
import { api } from '../../lib/api'
import Dialogo from './Dialogo'

const COLUMNAS = ['por_hacer', 'en_proceso', 'revision', 'hecho']
// 1 verde, 5 amarillo, 10 rojo, con paso gradual
const tono = (n) => (n <= 5 ? 120 - (n - 1) * 16.25 : 55 - (n - 5) * 11)
export const colorImportancia = (n) => `hsl(${tono(n)} 75% 58%)`

const enviar = (ruta, method, cuerpo) =>
  api(ruta, { method, headers: { 'Content-Type': 'application/json' }, body: cuerpo && JSON.stringify(cuerpo) })

export default function Tareas({ t }) {
  const [tareas, setTareas] = useState([])
  const [materias, setMaterias] = useState([])
  const [accion, setAccion] = useState(null) // { tipo: 'editar' | 'borrar', tarea }
  const [error, setError] = useState('')

  const cargar = () => api('/tareas').then(setTareas).catch(() => setError(t.error))
  useEffect(() => { cargar(); api('/materias').then(setMaterias).catch(() => {}) }, [])

  const mover = (id, columna) => enviar(`/tareas/${id}`, 'PATCH', { columna }).then(cargar).catch((e) => setError(e.message))
  const listo = () => { setAccion(null); cargar() }

  return (
    <main className="mx-auto max-w-6xl p-4 text-center">
      <Mascota />
      <h1 className="my-4 text-2xl font-extrabold">{t.muchoTrabajo}</h1>
      {error && <p role="alert">{error}</p>}
      <div className="grid gap-3 rounded-3xl bg-tarjeta p-3 text-left sm:grid-cols-2 lg:grid-cols-4">
        {COLUMNAS.map((columna, i) => (
          <section key={columna} className="min-h-64 rounded-2xl border-2 border-fondo p-2"
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => { const id = e.dataTransfer.getData('tarea'); if (id) mover(id, columna) }}>
            <h2 className="mb-2 text-center font-extrabold">{t.columnas[columna]}</h2>
            <ul className="flex flex-col gap-2">
              {tareas.filter((x) => x.columna === columna).map((x) => (
                <li key={x.id} draggable onDragStart={(e) => e.dataTransfer.setData('tarea', x.id)}
                  className={`ficha ${columna === 'hecho' ? 'grayscale' : ''}`} style={{ borderLeftColor: x.color }}>
                  <div className="flex items-start gap-2">
                    <span className="importancia" title={`${t.importancia}: ${x.importancia}`} style={{ background: colorImportancia(x.importancia) }}>{x.importancia}</span>
                    <button className="flex-1 cursor-pointer text-left font-bold break-words" title={t.editarTarea} onClick={() => setAccion({ tipo: 'editar', tarea: x })}>{x.titulo}</button>
                    <button className="quitar-clase" aria-label={`${t.borrar}: ${x.titulo}`} onClick={() => setAccion({ tipo: 'borrar', tarea: x })}>×</button>
                  </div>
                  <p className="text-sm font-bold"><span className="marca" style={{ background: x.color }} /> {x.materia}</p>
                  <p className="text-sm text-suave">{x.fecha_limite ? x.fecha_limite.split('-').reverse().join('/') : t.sinFecha}</p>
                  <div className="flex justify-between">
                    <button className="flecha" disabled={i === 0} aria-label={t.anterior} onClick={() => mover(x.id, COLUMNAS[i - 1])}>◀</button>
                    <button className="flecha" disabled={i === 3} aria-label={t.siguiente} onClick={() => mover(x.id, COLUMNAS[i + 1])}>▶</button>
                  </div>
                </li>
              ))}
            </ul>
            {columna === 'por_hacer' && (
              <button className="opcion mt-2 w-full" disabled={!materias.length} onClick={() => setAccion({ tipo: 'editar' })}>+ {t.nuevaTarea}</button>
            )}
            {columna === 'por_hacer' && !materias.length && <p className="text-sm text-suave">{t.primeroMateria}</p>}
          </section>
        ))}
      </div>
      {accion && <Dialogo t={t} accion={accion} materias={materias} enviar={enviar} cerrar={() => setAccion(null)} listo={listo} />}
    </main>
  )
}