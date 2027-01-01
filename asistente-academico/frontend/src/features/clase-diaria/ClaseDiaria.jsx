import { useEffect, useState } from 'react'
import Mascota from '../../components/mascota/Mascota'
import { api } from '../../lib/api'
import Materias from '../apuntes/Materias'
import Envio from './Envio'

export default function ClaseDiaria({ t, verApuntes }) {
  const [modo, setModo] = useState(null)       // 'grabar' | 'importar'
  const [materia, setMateria] = useState(null)
  const [clase, setClase] = useState(null)     // { id, numero } o { nueva: true }
  const [clases, setClases] = useState(null)   // lista al elegir «Clase existente»

  useEffect(() => { setClase(null); setClases(null) }, [materia])

  const atras = () => {
    if (clase) setClase(null)
    else if (clases) setClases(null)
    else if (materia) setMateria(null)
    else setModo(null)
  }
  const verExistentes = () => api(`/materias/${materia.id}/clases`).then(setClases).catch(() => setClases([]))

  const pregunta = (titulo, opciones) => (
    <main className="mx-auto max-w-xl p-4 text-center">
      <Mascota />
      <h1 className="my-4 text-2xl font-extrabold">{titulo}</h1>
      <section className="flex flex-wrap justify-center gap-4 rounded-3xl bg-tarjeta p-5">{opciones}</section>
    </main>
  )
  const opcion = (texto, alElegir, clave) => <button key={clave ?? texto} className="opcion min-w-36 flex-1 py-8" onClick={alElegir}>{texto}</button>

  let pantalla
  if (!modo) pantalla = pregunta(t.ayudo, [opcion(t.grabar, () => setModo('grabar')), opcion(t.importar, () => setModo('importar'))])
  else if (!materia) pantalla = <Materias t={t} titulo={t.deQueMateria} elegir={setMateria} seguirAlCrear />
  else if (clase) pantalla = <Envio t={t} modo={modo} materia={materia} clase={clase} verApuntes={verApuntes} />
  else if (clases) pantalla = pregunta(t.queClase, clases.length
    ? clases.map((c) => opcion(`${t.claseN} ${c.numero}`, () => setClase(c), c.id))
    : <p className="text-suave">{t.sinClases}</p>)
  else pantalla = pregunta(t.queClase, [opcion(t.existente, verExistentes), opcion(t.claseNueva, () => setClase({ nueva: true }))])

  return (
    <>
      {modo && <div className="text-center"><button className="opcion" onClick={atras}>← {t.atras}</button></div>}
      {pantalla}
    </>
  )
}