import { useEffect, useState } from 'react'
import Markdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import Mascota from '../../components/mascota/Mascota'
import { api } from '../../lib/api'
import Mermaid from './Mermaid'
import Imprimible from './Imprimible'
import Voz from './Voz'
import BorrarClase from './BorrarClase'
export default function Visor({ t, materia, oscuro, claseInicial = null }) {
  const [clases, setClases] = useState([])
  const [clase, setClase] = useState(null)
  const [datos, setDatos] = useState(null)
  const [vista, setVista] = useState('apuntes')
  const [aviso, setAviso] = useState(t.cargando)
  const [mapa, setMapa] = useState(0)
  const [imprimiendo, setImprimiendo] = useState(false)
  const [elegida, setElegida] = useState(null)
  const [mensaje, setMensaje] = useState('')
  const [porBorrar, setPorBorrar] = useState(null)
  const quitar = (borrada) => {
    const quedan = clases.filter((c) => c.id !== borrada.id)
    setClases(quedan)
    setPorBorrar(null)
    if (borrada.id === clase?.id) {
      setClase(quedan.at(-1) ?? null)
      if (!quedan.length) { setDatos(null); setAviso(t.sinClases) }
    }
  }
  const crearTarea = () =>
    api('/tareas', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ nota_id: elegida }),
    })
      .then(() => setMensaje(t.tareaCreada))
      .catch((e) => setMensaje(e.estado === 409 ? t.tareaRepetida : t.error))

  useEffect(() => {
    setClase(null)
    setDatos(null)
    setVista('apuntes')
    setAviso(t.cargando)
    api(`/materias/${materia.id}/clases`)
      .then((c) => {
        setClases(c)
        setClase(c.find((x) => x.id === claseInicial) ?? c.at(-1) ?? null)
        if (!c.length) setAviso(t.sinClases)
      })
      .catch(() => setAviso(t.error))
  }, [materia.id, claseInicial])

  useEffect(() => {
    if (!clase) return
    let vigente = true
    setDatos(null)
    setMapa(0)
    setImprimiendo(false)
    setElegida(null)
    setMensaje('')
    setAviso(t.cargando)
    api(`/clases/${clase.id}/apuntes`)
      .then((d) => vigente && setDatos(d))
      .catch((e) => vigente && setAviso(e.estado === 404 ? t.sinApuntes : t.error))
    return () => {
      vigente = false
    }
  }, [clase])
  if (vista === 'voz' && clase) {
    return <Voz t={t} materia={materia} clases={clases} clase={clase} elegir={setClase} salir={() => setVista('apuntes')} />
  }
  return (
    <main className="mx-auto grid max-w-6xl gap-4 p-4 md:grid-cols-[11rem_1fr_10rem]">
      <aside className="text-center">
        <Mascota tam={90} />
        <h1 className="mb-3 font-extrabold">{materia.nombre}</h1>
        <nav className="flex max-h-[55vh] gap-2 overflow-auto md:flex-col">
          {clases.map((c) => (
            <div key={c.id} className="flex shrink-0 items-center gap-1">
              <button className="opcion flex-1" aria-current={c.id === clase?.id} onClick={() => setClase(c)}>
                {t.claseN} {c.numero}
              </button>
              <button className="quitar-clase" aria-label={`${t.borrarClase}: ${c.numero}`} onClick={() => setPorBorrar(c)}>×</button>
            </div>
          ))}
        </nav>
      </aside>

      <article className="apuntes min-h-[60vh] min-w-0 rounded-3xl bg-tarjeta p-6">
        {!datos ? (
          <p className="text-suave">{aviso}</p>
        ) : vista === 'mapas' ? (
          datos.mapas[mapa] && <Mermaid key={mapa} codigo={datos.mapas[mapa]} oscuro={oscuro} />
        ) : vista === 'notas' ? (
          datos.notas.length ? (
            <ul className="notas">
              {datos.notas.map((n) => (
                <li key={n.id}>
                  <button
                    aria-pressed={n.id === elegida}
                    onClick={() => {
                      setElegida(n.id)
                      setMensaje('')
                    }}
                  >
                    {n.texto}
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-suave">{t.sinNotas}</p>
          )
        ) : (
          <Markdown remarkPlugins={[remarkGfm]}>{datos.markdown}</Markdown>
        )}
      </article>

      <div className="flex flex-wrap content-start gap-2 md:flex-col">
        {['apuntes', 'mapas', 'notas'].map((v) => (
          <button
            key={v}
            className="opcion"
            aria-current={v === vista}
            onClick={() => setVista(v)}
          >
            {t.vistas[v]}
          </button>
        ))}
        {vista === 'mapas' && datos?.mapas.length > 1 && (
          <>
            <button className="opcion" disabled={mapa === 0} onClick={() => setMapa(mapa - 1)}>
              {t.anterior}
            </button>
            <button
              className="opcion"
              disabled={mapa === datos.mapas.length - 1}
              onClick={() => setMapa(mapa + 1)}
            >
              {t.siguiente}
            </button>
          </>
        )}
        {vista === 'notas' && (
          <>
            <button className="opcion" disabled={!elegida} onClick={crearTarea}>
              {t.aTarea}
            </button>
            <p role="status" className="text-sm text-suave">
              {mensaje || t.eligeNota}
            </p>
          </>
        )}
        <button className="opcion" disabled={!datos} onClick={() => setVista('voz')}>
          {t.voz}
        </button>
        <button className="opcion" disabled={!datos} onClick={() => setImprimiendo(true)}>
          {t.pdf}
        </button>
      </div>

      {imprimiendo && datos && (
        <Imprimible
          t={t}
          titulo={`${materia.nombre} - ${t.claseN} ${clase?.numero ?? ''}`}
          datos={datos}
          terminar={() => setImprimiendo(false)}
        />
      )}
      {porBorrar && (
        <BorrarClase t={t} materia={materia} clase={porBorrar} cerrar={() => setPorBorrar(null)} borrada={() => quitar(porBorrar)} />
      )}
    </main>
  )
}