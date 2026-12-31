import pytest
from fastapi.testclient import TestClient

from app.core.config import ajustes
from app.db.conexion import conectar
from app.main import app
from app.workers.limpieza import borrar_vencidos


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    monkeypatch.setattr(ajustes, "carpeta_datos", tmp_path)
    monkeypatch.setattr(ajustes, "trabajador", False)
    with TestClient(app, base_url="http://127.0.0.1") as c:
        yield c


def test_materias_y_clases(cliente):
    m = cliente.post("/api/materias", json={"nombre": "Compi 2"}).json()
    assert cliente.post("/api/materias", json={"nombre": "compi 2"}).status_code == 409
    url = f"/api/materias/{m['id']}/clases"
    assert [cliente.post(url, json={}).json()["numero"] for _ in range(2)] == [1, 2]


def test_origen_ajeno(cliente):
    assert cliente.get("/api/materias", headers={"origin": "http://malo.com"}).status_code == 403


@pytest.mark.parametrize("minutos, queda", [(10, True), (30, False), (None, True)])
def test_borrado_de_audio(cliente, tmp_path, minutos, queda):
    audio = tmp_path / "a.mp3"
    audio.write_bytes(b"x")
    ahora = 1_000_000
    generado = None if minutos is None else ahora - minutos * 60
    con = conectar()
    con.execute("INSERT INTO materia (id, nombre) VALUES (1, 'M')")
    con.execute("INSERT INTO clase (id, materia_id, numero, generado_en) VALUES (1, 1, 1, ?)", (generado,))
    con.execute("INSERT INTO grabacion (clase_id, ruta) VALUES (1, 'a.mp3')")
    borrar_vencidos(con, ahora)
    con.close()
    assert audio.exists() is queda
