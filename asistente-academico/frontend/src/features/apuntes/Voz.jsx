import { useEffect, useRef, useState } from 'react'
import Mascota from '../../components/mascota/Mascota'
import { api } from '../../lib/api'

const VELOCIDADES = [1, 1.25, 1.5, 0.75]

export default function Voz({ t, materia, clases, clase, elegir, salir }) {
  const audio = useRef(null)
  const [resumen, setResumen] = useState(null)
  const [aviso, setAviso] = useState(t.preparando)
  const [sonando, setSonando] = useState(false)
  const [frase, setFrase] = useState('')
  const [velocidad, setVelocidad] = useState(1)
  const idioma = document.documentElement.lang === 'en' ? 'en' : 'es'

  useEffect(() => {
    let vigente = true
    setResumen(null)
    setSonando(false)
    setFrase('')
    setAviso(t.preparando)
    api(`/clases/${clase.id}/voz?idioma=${idioma}`, { method: 'POST' })
      .then((r) => vigente && setResumen(r))
      .catch((e) => vigente && setAviso(`${t.errorVoz} ${e.message ?? ''}`))
    return () => { vigente = false }
  }, [clase.id, idioma])

  useEffect(() => { if (resumen) audio.current.playbackRate = velocidad }, [velocidad, resumen])

  const avanzar = () => setFrase(resumen.frases.findLast((f) => f.inicio <= audio.current.currentTime)?.texto ?? '')

  return (
    <main className="mx-auto grid max-w-6xl gap-4 p-4 md:grid-cols-[11rem_1fr_10rem]">
      <aside className="text-center">
        <h1 className="mb-3 font-extrabold">{materia.nombre}</h1>
        <nav className="flex max-h-[65vh] gap-2 overflow-auto md:flex-col">
          {clases.map((c) => (
            <button key={c.id} className="opcion shrink-0" aria-current={c.id === clase.id} onClick={() => elegir(c)}>
              {t.claseN} {c.numero}
            </button>
          ))}
        </nav>
      </aside>

      <section className="flex min-h-[60vh] flex-col items-center justify-center gap-6 rounded-3xl bg-tarjeta p-6 text-center">
        <Mascota tam={240} hablando={sonando} />
        <p className="w-full rounded-2xl bg-fondo p-5 text-lg leading-relaxed">{resumen ? frase || resumen.frases[0].texto : aviso}</p>
        {resumen && (
          <audio ref={audio} src={resumen.audio} autoPlay onTimeUpdate={avanzar}
            onPlay={() => setSonando(true)} onPause={() => setSonando(false)}
            onLoadedMetadata={() => { audio.current.playbackRate = velocidad }} />
        )}
      </section>

      <div className="flex flex-wrap content-start gap-2 md:flex-col">
        <button className="opcion" disabled={!resumen} onClick={() => (sonando ? audio.current.pause() : audio.current.play())}>
          {sonando ? t.pausa : t.reanudar}
        </button>
        <button className="opcion" onClick={() => setVelocidad(VELOCIDADES[(VELOCIDADES.indexOf(velocidad) + 1) % VELOCIDADES.length])}>
          {t.velocidad} x{velocidad}
        </button>
        {resumen && <a className="opcion text-center" href={resumen.audio} download={`${materia.nombre} - ${t.claseN} ${clase.numero}.mp3`}>{t.exportarMp3}</a>}
        <button className="opcion" onClick={salir}>{t.verApuntes}</button>
      </div>
    </main>
  )
}