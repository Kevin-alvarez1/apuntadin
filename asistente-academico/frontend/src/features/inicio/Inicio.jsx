import Mascota from '../../components/mascota/Mascota'

const MODULOS = ['clase', 'apuntes', 'repaso', 'tareas']

export default function Inicio({ t, ir }) {
  return (
    <main className="mx-auto max-w-xl p-4 text-center">
      <Mascota tam={190} />
      <h1 className="my-5 text-2xl font-extrabold">{t.bienvenida}</h1>
      <div className="grid grid-cols-2 gap-4 rounded-3xl bg-tarjeta p-4">
        {MODULOS.map((m) => (
          <button key={m} className="opcion py-7 text-lg" style={{ borderColor: `var(--${m})` }} onClick={() => ir(m)}>
            {t[m]}
          </button>
        ))}
      </div>
    </main>
  )
}