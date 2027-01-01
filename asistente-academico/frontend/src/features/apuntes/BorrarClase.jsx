import { useEffect, useRef, useState } from 'react'
import { api } from '../../lib/api'

export default function BorrarClase({ t, materia, clase, cerrar, borrada }) {
  const dialogo = useRef(null)
  const [texto, setTexto] = useState('')
  const [error, setError] = useState('')
  const frase = `${materia.nombre} - ${t.claseN} ${clase.numero}`
  const coincide = texto.trim().toLowerCase() === frase.toLowerCase()

  useEffect(() => { dialogo.current.showModal() }, [])

  const confirmar = (e) => {
    e.preventDefault()
    if (!coincide) return
    api(`/clases/${clase.id}`, { method: 'DELETE', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ confirmacion: texto }) })
      .then(borrada)
      .catch((err) => setError(err.message || t.error))
  }

  return (
    <dialog ref={dialogo} className="aviso" onClose={cerrar}>
      <form onSubmit={confirmar} className="flex flex-col gap-3">
        <h2 className="text-xl font-extrabold">{t.borrarClase}</h2>
        <p>{t.avisoBorrarClase}</p>
        <label className="text-suave">
          {t.escribeNombre} <strong className="text-texto select-none">{frase}</strong>
          <input autoFocus value={texto} onChange={(e) => setTexto(e.target.value)} />
        </label>
        {error && <p role="alert">{error}</p>}
        <div className="flex justify-end gap-2">
          <button type="button" className="opcion" onClick={cerrar}>{t.cancelar}</button>
          <button className="opcion" aria-current="true" disabled={!coincide}>{t.borrar}</button>
        </div>
      </form>
    </dialog>
  )
}