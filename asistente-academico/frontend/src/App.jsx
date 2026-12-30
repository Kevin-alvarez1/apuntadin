import { useEffect, useState } from 'react'
import Inicio from './features/inicio/Inicio'
import es from './i18n/es.json'
import en from './i18n/en.json'

export default function App() {
  const [idioma, setIdioma] = useState('es')
  const [oscuro, setOscuro] = useState(false)
  const t = idioma === 'es' ? es : en

  useEffect(() => {
    document.documentElement.dataset.theme = oscuro ? 'dark' : 'light'
    document.documentElement.lang = idioma
  }, [oscuro, idioma])

  const boton = 'rounded-full bg-boton px-4 py-2 text-boton-texto'
  return (
    <>
      <header className="flex justify-between p-4">
        <button className={boton} onClick={() => setOscuro(!oscuro)}>{t.tema}</button>
        <button className={boton} onClick={() => setIdioma(idioma === 'es' ? 'en' : 'es')}>{t.idioma}</button>
      </header>
      <Inicio t={t} />
    </>
  )
}
