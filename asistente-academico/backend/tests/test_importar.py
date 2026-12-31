import pytest
from pypdf import PdfWriter

from app.services.documentos.texto import SinTexto, extraer
from app.db.conexion import conectar
from app.services.ia.apuntes import Nota, Resultado
from app.workers import cola
from test_basico import cliente  # noqa: F401  (fixture)


def _importar(cliente):
    m = cliente.post("/api/materias", json={"nombre": "Historia"}).json()
    c = cliente.post(f"/api/materias/{m['id']}/clases", json={}).json()
    archivos = {"archivo": ("../../clase.txt", b"Hay examen el lunes.")}
    return c["id"], cliente.post(f"/api/clases/{c['id']}/importar", files=archivos).json()["trabajo_id"]


def _procesar():
    con = conectar()
    cola.procesar_siguiente(con)
    con.close()


def test_recorrido_completo(cliente, monkeypatch, tmp_path):
    resultado = Resultado(titulo="Examen", apuntes_markdown="# Clase", mapas=["flowchart TD; A-->B"],
                          notas=[Nota(texto="Examen el lunes")])
    monkeypatch.setattr(cola, "generar_apuntes", lambda texto: resultado)
    clase, trabajo = _importar(cliente)
    _procesar()
    assert cliente.get(f"/api/trabajos/{trabajo}").json()["estado"] == "listo"
    assert cliente.get(f"/api/clases/{clase}/apuntes").json()["notas"][0]["texto"] == "Examen el lunes"
    assert not list((tmp_path / "importados").iterdir())


def test_si_falla_se_conserva_y_se_reintenta(cliente, monkeypatch, tmp_path):
    def fallar(texto):
        raise RuntimeError("sin cuota")

    monkeypatch.setattr(cola, "generar_apuntes", fallar)
    _, trabajo = _importar(cliente)
    _procesar()
    assert cliente.get(f"/api/trabajos/{trabajo}").json()["error"] == "sin cuota"
    assert len(list((tmp_path / "importados").iterdir())) == 1
    assert cliente.post(f"/api/trabajos/{trabajo}/reintentar").status_code == 202


def test_pdf_sin_texto_y_saltos(tmp_path):
    ruta = tmp_path / "vacio.pdf"
    w = PdfWriter()
    w.add_blank_page(200, 200)
    w.write(ruta)
    with pytest.raises(SinTexto):
        extraer(ruta)
    r = Resultado(titulo="t", apuntes_markdown="# A\\n\\nB", mapas=[], notas=[])
    assert r.apuntes_markdown == "# A\n\nB"
