"""Graba el audio de Google Chrome (y opcionalmente el micrófono) en MP3. Windows 11.

    python grabar.py              pregunta si incluir el micrófono
    python grabar.py --mic        con micrófono
    python grabar.py --sin-mic    solo Chrome
Abre Chrome antes de empezar. Se detiene con Ctrl+C.
Cada 2 horas pregunta si se corta o se extiende.
"""
import argparse
import ctypes
import threading
from datetime import datetime
from pathlib import Path

import lameenc
import numpy as np
import psutil

FRECUENCIA = 16000
LIMITE_S = 2 * 3600    # cada cuánto se pregunta
ESPERA_S = 10 * 60     # sin respuesta en este tiempo, se corta
NAVEGADOR = "chrome.exe"
DESTINO = Path(__file__).resolve().parents[1] / "data" / "audio_temp"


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


def raices_de_chrome() -> list[int]:
    """Devuelve los PID de Chrome que no tienen otro proceso Chrome como padre."""
    padres = {
        proceso.info["pid"]: proceso.info["ppid"]
        for proceso in psutil.process_iter(["pid", "ppid", "name"])
        if (proceso.info["name"] or "").lower() == NAVEGADOR
    }
    return [pid for pid, padre in padres.items() if padre not in padres]


def preguntar_microfono() -> bool:
    return input("¿Incluir tu micrófono? (s/n): ").strip().lower().startswith("s")


def main() -> None:
    import capture_system_or_process_audio as cspa

    opciones = argparse.ArgumentParser()
    grupo = opciones.add_mutually_exclusive_group()
    grupo.add_argument("--mic", dest="mic", action="store_true", default=None)
    grupo.add_argument("--sin-mic", dest="mic", action="store_false")
    con_mic = opciones.parse_args().mic

    raices = raices_de_chrome()
    if not raices:
        raise SystemExit("Chrome no está abierto. Ábrelo y vuelve a intentarlo.")
    if con_mic is None:
        con_mic = preguntar_microfono()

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

    escritas = 0
    try:
        with cspa.capture(fuentes, output_converter=formato, silence_on_idle=True) as flujo:
            print(f"Grabando Chrome{' + micrófono' if con_mic else ''} en {archivo}\nCtrl+C para detener.")
            while True:
                lectura = flujo.read(frames=FRECUENCIA // 10, timeout_ms=250)
                for bloque in lectura.blocks:
                    audio = bloque.to_numpy().reshape(-1) * 32767
                    escritor.escribir(audio)
                    escritas += len(audio)
                    nivel = float(np.abs(audio).max()) / 32767 if len(audio) else 0.0
                    print(f"\r{escritas // FRECUENCIA:5d} s  {'#' * int(min(nivel, 1) * 20):<20}", end="", flush=True)
                if lectura.failure is not None:
                    print(f"\nLa captura se detuvo: {lectura.failure} (¿cerraste Chrome?)")
                    break
                if limite.hay_que_cortar(escritas / FRECUENCIA):
                    print("\nSe cortó al llegar al límite.")
                    break
    except KeyboardInterrupt:
        print("\nDeteniendo…")
    finally:
        escritor.cerrar()
    print(f"Listo: {archivo}")


if __name__ == "__main__":
    main()
