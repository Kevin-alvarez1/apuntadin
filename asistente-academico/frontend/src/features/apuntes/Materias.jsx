import { useEffect, useState } from 'react'
import Mascota from '../../components/mascota/Mascota'
import { api } from '../../lib/api'

export default function Materias({ t, elegir }) {
  const [materias, setMaterias] = useState(null)
  const [error, setError] = useState(false)
  useEffect(() => { api('/materias').then(setMaterias).catch(() => setError(true)) }, [])
  return (
    <main className="mx-auto max-w-xl p-4 text-center">
      <Mascota />
      <h1 className="my-4 text-2xl font-extrabold">{t.elige}</h1>
      <section className="rounded-3xl bg-tarjeta p-5">
        <h2 className="mb-3 text-suave">{error ? t.error : materias?.length === 0 ? t.sinMaterias : t.disponibles}</h2>
        <div className="flex flex-wrap justify-center gap-3">
          {materias?.map((m) => <button key={m.id} className="opcion" onClick={() => elegir(m)}>{m.nombre}</button>)}
        </div>
      </section>
    </main>
  )
}