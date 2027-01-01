import { useEffect, useState } from 'react'
import Mascota from './components/mascota/Mascota'
import Materias from './features/apuntes/Materias'
import Visor from './features/apuntes/Visor'
import Inicio from './features/inicio/Inicio'
import en from './i18n/en.json'
import es from './i18n/es.json'
import ClaseDiaria from './features/clase-diaria/ClaseDiaria' 
import Tareas from './features/tareas/Tareas'

export default function App() {
  const [idioma, setIdioma] = useState('es')
  const [oscuro, setOscuro] = useState(false)
  const [modulo, setModulo] = useState('inicio')
  const [materia, setMateria] = useState(null)
  const t = idioma === 'es' ? es : en
  const [claseInicial, setClaseInicial] = useState(null)
  useEffect(() => {
    document.documentElement.dataset.theme = oscuro ? 'dark' : 'light'
    document.documentElement.lang = idioma
  }, [oscuro, idioma])

  const ir = (m) => { setModulo(m); setMateria(null); setClaseInicial(null) }
  const verApuntes = (m, claseId) => { setModulo('apuntes'); setMateria(m); setClaseInicial(claseId) }
  return (
    <>
      <header className="flex justify-between gap-2 p-4">
        <button className="opcion" aria-label={t.tema} onClick={() => setOscuro(!oscuro)}>{oscuro ? '☀️' : '🌙'}</button>
        {modulo !== 'inicio' && <button className="opcion" onClick={() => (materia ? setMateria(null) : ir('inicio'))}>{t.volver}</button>}
        <button className="opcion" onClick={() => setIdioma(idioma === 'es' ? 'en' : 'es')}>ES/EN</button>
      </header>
      {modulo === 'inicio' ? <Inicio t={t} ir={ir} />
        : modulo === 'apuntes' ? (materia
            ? <Visor t={t} materia={materia} oscuro={oscuro} claseInicial={claseInicial} />
            
            : <Materias t={t} elegir={setMateria} />)
            : modulo === 'clase' ? <ClaseDiaria t={t} verApuntes={verApuntes} />
            : modulo === 'tareas' ? <Tareas t={t} />
        : <main className="p-4 text-center"><Mascota /><h1 className="mt-4 text-2xl font-extrabold">{t[modulo]}</h1><p className="text-suave">{t.pronto}</p></main>}
    </>
  )
}