const MODULOS = ['clase', 'apuntes', 'repaso', 'tareas']

export default function Inicio({ t }) {
  return (
    <main className="mx-auto max-w-xl p-6 text-center">
      <h1 className="mb-6 text-2xl font-semibold">{t.bienvenida}</h1>
      <div className="grid grid-cols-2 gap-4">
        {MODULOS.map((m) => (
          <button key={m} className="rounded-2xl border-2 bg-tarjeta p-6" style={{ borderColor: `var(--${m})` }}>
            {t[m]}
          </button>
        ))}
      </div>
    </main>
  )
}
