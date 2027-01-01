"""Graba el audio de un navegador (y opcionalmente el micrófono) en MP3. Windows 11.

    python grabar.py --servicio   espera las órdenes de la app
    python grabar.py              grabación manual (Ctrl+C para detener)
El navegador se elige con NAVEGADOR en el .env.
Cada 2 horas pregunta si se corta o se extiende.
"""
import argparse
import ctypes
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

import lameenc
import numpy as np
import psutil

FRECUENCIA = 16000
LIMITE_S = 2 * 3600    # cada cuánto se pregunta
ESPERA_S = 10 * 60     # sin respuesta en este tiempo, se corta
RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "data"
DESTINO = DATOS / "audio_temp"
API = "http://127.0.0.1:8000/api/grabador/latido"
EJECUTABLES = {"chrome": "chrome.exe", "brave": "brave.exe", "edge": "msedge.exe",
               "opera": "opera.exe", "firefox": "firefox.exe", "vivaldi": "vivaldi.exe"}


class EscritorMp3:
    """Un solo MP3, escrito a medida que se graba."""

    def __init__(self, ruta: Path):
        self.codificador = lameenc.Encoder()
        self.codificador.set_bit_rate(48)
        self.codificador.set_in_sample_rate(FRECUENCIA)
        self.codificador.set_channels(1)
        self.codificador.set_quality(2)
        self.archivo = ruta.open("wb")

    def escribir(self, audio: np.ndarray) -> None:
        pcm = np.clip(audio, -32768, 32767).astype(np.int16)
        self.archivo.write(self.codificador.encode(pcm.tobytes()))
        self.archivo.flush()

    def cerrar(self) -> None:
        self.archivo.write(self.codificador.flush())
        self.archivo.close()


def mostrar_ventana() -> bool | None:
    """Ventana Sí/No de Windows. True = extender, False = cortar."""
    opciones = 0x4 | 0x20 | 0x1000 | 0x10000  # Sí/No, pregunta, siempre visible
    boton = ctypes.windll.user32.MessageBoxW(
        None,
        "La grabación llegó al límite.\n\n¿Extenderla 2 horas más?\n"
        "Sí: seguir grabando.  No: cortar y guardar.\n"
        "Sin respuesta en 10 minutos se corta.",
        "Asistente Académico", opciones)
    return {6: True, 7: False}.get(boton)


class Limite:
    """Pregunta al llegar al límite sin detener la grabación."""

    def __init__(self):
        self.siguiente = LIMITE_S
        self.hilo = None
        self.respuesta = None

    def _preguntar(self) -> None:
        self.respuesta = mostrar_ventana()

    def hay_que_cortar(self, segundos: float) -> bool:
        if segundos < self.siguiente:
            return False
        if self.hilo is None:
            self.hilo = threading.Thread(target=self._preguntar, daemon=True)
            self.hilo.start()
        if self.respuesta:
            self.siguiente += LIMITE_S
            self.hilo = self.respuesta = None
            return False
        return self.respuesta is False or segundos - self.siguiente >= ESPERA_S


def navegador() -> str:
    """Ejecutable del navegador configurado (variable de entorno o .env)."""
    valor = os.environ.get("NAVEGADOR", "")
    env = RAIZ / ".env"
    if not valor and env.exists():
        for linea in env.read_text(encoding="utf-8-sig").splitlines():
            clave, _, resto = linea.partition("=")
            if clave.strip() == "NAVEGADOR":
                valor = resto.strip().strip("\"'")
    valor = (valor or "chrome").lower()
    return EJECUTABLES.get(valor, valor if valor.endswith(".exe") else f"{valor}.exe")


def procesos_raiz(ejecutable: str) -> list[int]:
    """PID principal: el proceso del navegador cuyo padre no es el mismo navegador."""
    padres = {p.info["pid"]: p.info["ppid"]
              for p in psutil.process_iter(["pid", "ppid", "name"])
              if (p.info["name"] or "").lower() == ejecutable}
    return [pid for pid, padre in padres.items() if padre not in padres]


def grabar(con_mic: bool, detener=lambda segundos, nivel: False) -> Path:
    """Graba hasta Ctrl+C, el límite o que detener() devuelva True."""
    import capture_system_or_process_audio as cspa

    ejecutable = navegador()
    raices = procesos_raiz(ejecutable)
    if not raices:
        raise RuntimeError(f"{ejecutable} no está abierto. Ábrelo y vuelve a intentarlo.")

    # "tree" incluye los procesos hijos, que son los que reproducen el audio
    fuentes = [cspa.process(pid, scope="tree") for pid in raices]
    if con_mic:
        fuentes.append(cspa.microphone())

    carpeta = DESTINO / datetime.now().strftime("%Y%m%d-%H%M%S")
    carpeta.mkdir(parents=True)
    archivo = carpeta / "clase.mp3"
    escritor = EscritorMp3(archivo)
    limite = Limite()
    formato = cspa.OutputConverter(rate=FRECUENCIA, channels=1, sample_format=cspa.SampleType.F32)

    escritas, nivel = 0, 0.0
    try:
        with cspa.capture(fuentes, output_converter=formato, silence_on_idle=True) as flujo:
            print(f"Grabando {ejecutable}{' + micrófono' if con_mic else ''} en {archivo}")
            while not detener(escritas // FRECUENCIA, nivel):
                lectura = flujo.read(frames=FRECUENCIA // 10, timeout_ms=250)
                for bloque in lectura.blocks:
                    audio = bloque.to_numpy().reshape(-1) * 32767
                    escritor.escribir(audio)
                    escritas += len(audio)
                    nivel = min(float(np.abs(audio).max()) / 32767, 1.0) if len(audio) else 0.0
                    print(f"\r{escritas // FRECUENCIA:5d} s  {'#' * int(nivel * 20):<20}", end="", flush=True)
                if lectura.failure is not None:
                    print(f"\nLa captura se detuvo: {lectura.failure}")
                    break
                if limite.hay_que_cortar(escritas / FRECUENCIA):
                    print("\nSe cortó al llegar al límite.")
                    break
    except KeyboardInterrupt:
        print("\nDeteniendo…")
    finally:
        escritor.cerrar()
    print(f"\nListo: {archivo}")
    return archivo


def latir(reporte: dict) -> dict | None:
    """Informa a la API y recibe la orden. None si no responde."""
    pedido = urllib.request.Request(API, json.dumps(reporte).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(pedido, timeout=5) as r:
            return json.load(r)
    except urllib.error.HTTPError as error:
        print(f"La API rechazó el aviso: {error.code}")
        return {"orden": "nada"}
    except OSError:
        return None


def atender(orden: dict) -> None:
    """Graba lo que pidió la app y le entrega el resultado."""
    reporte = {"estado": "grabando", "clase_id": orden["clase_id"], "segundos": 0, "nivel": 0}
    parar, fin = threading.Event(), threading.Event()

    def avisar():  # en otro hilo, para no frenar la captura
        while not fin.is_set():
            if (latir(dict(reporte)) or {}).get("orden") == "parar":
                parar.set()
            fin.wait(1)

    def detener(segundos, nivel):
        reporte.update(segundos=segundos, nivel=round(nivel, 2))
        return parar.is_set()

    hilo = threading.Thread(target=avisar, daemon=True)
    hilo.start()
    try:
        archivo = grabar(orden["microfono"], detener)
        final = {"estado": "terminado", "archivo": archivo.relative_to(DATOS).as_posix()}
    except Exception as error:
        print(f"Error: {error}")
        final = {"estado": "error", "error": str(error)}
    finally:
        fin.set()
        hilo.join()
    while latir({**final, "clase_id": orden["clase_id"]}) is None:
        time.sleep(2)


def servicio() -> None:
    print(f"Grabador listo ({navegador()}). Deja esta ventana abierta y usa la app.")
    while True:
        orden = latir({"estado": "libre"})
        if orden and orden["orden"] == "grabar":
            atender(orden)
        time.sleep(1)

def registrar() -> None:
    """Permite abrir el grabador desde la app con apuntadin:// (solo para tu usuario)."""
    import winreg

    # sin «%1»: lo que venga en el enlace nunca llega al programa
    orden = f'"{sys.executable}" "{Path(__file__).resolve()}" --servicio'
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Classes\apuntadin") as clave:
        winreg.SetValueEx(clave, "", 0, winreg.REG_SZ, "URL:Grabador del Asistente")
        winreg.SetValueEx(clave, "URL Protocol", 0, winreg.REG_SZ, "")
        with winreg.CreateKey(clave, r"shell\open\command") as comando:
            winreg.SetValueEx(comando, "", 0, winreg.REG_SZ, orden)
    print("Listo: ya puedes abrir el grabador desde la app.")

def ya_abierto() -> bool:
    """Evita dos grabadores a la vez: cada uno grabaría la misma clase."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW(None, False, "AsistenteAcademicoGrabador")  # dura lo que el proceso
    return ctypes.get_last_error() == 183  # ya existía

def main() -> None:
    opciones = argparse.ArgumentParser()
    opciones.add_argument("--servicio", action="store_true", help="esperar órdenes de la app")
    opciones.add_argument("--mic", action="store_true", help="grabación manual con micrófono")
    opciones.add_argument("--registrar", action="store_true", help="activar el botón «Abrir grabador»")
    elegidas = opciones.parse_args()
    if elegidas.registrar:
        return registrar()
    if elegidas.servicio and ya_abierto():
        return print("El grabador ya está abierto.")
    try:
        servicio() if elegidas.servicio else grabar(elegidas.mic)
    except KeyboardInterrupt:
        print("\nGrabador cerrado.")


if __name__ == "__main__":
    main()
