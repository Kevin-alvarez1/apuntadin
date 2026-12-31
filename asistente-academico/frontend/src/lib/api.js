export async function api(ruta, opciones) {
  const r = await fetch(`/api${ruta}`, opciones)
  if (!r.ok) throw Object.assign(new Error((await r.json().catch(() => ({}))).detail), { estado: r.status })
  return r.json()
}