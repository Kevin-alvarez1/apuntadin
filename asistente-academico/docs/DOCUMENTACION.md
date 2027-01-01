# Asistente Académico: documentación técnica

Estado a 31 de diciembre de 2026.

## 1. Qué es y qué categoría tiene

Aplicación web **local**, de un solo usuario, que convierte el material de una clase (audio, video, documentos o enlaces) en apuntes, mapas conceptuales, notas y resúmenes en voz.

**Categoría:** aplicación de estudio **asistida por IA generativa**, con un **flujo automatizado** de procesamiento.

**No es un agente de IA.** El modelo no decide pasos, no usa herramientas ni actúa por su cuenta: recibe un material y devuelve un resultado con formato fijo. El orden de los pasos lo define el código. El cambio a un modelo de respaldo también es una regla fija.

## 2. Arquitectura

```mermaid
flowchart LR
  U["Navegador (React)"] --> API["API (FastAPI, en Docker)"]
  G["Grabador (Windows, fuera de Docker)"] --> D[("data/")]
  API --> DB[("SQLite")]
  API --> Q["Cola de trabajos"]
  Q --> W["Whisper (local, GPU o CPU)"]
  Q --> GM["Gemini (nube)"]
  API --> P["Piper (voz local)"]
```

| Carpeta | Contenido |
| --- | --- |
| `backend/app/api` | Rutas: materias, clases, tareas, voz |
| `backend/app/services` | IA, documentos, transcripción y voz |
| `backend/app/workers` | Cola de trabajos y borrado programado |
| `backend/app/db` | Esquema y conexión SQLite |
| `frontend/src` | Pantallas, mascota, idiomas y tema |
| `grabador` | Captura de audio en Windows |
| `data` | Base de datos y archivos del usuario (fuera de Git) |

## 3. Funcionamiento

### 3.1 Organización
El contenido se organiza en **materias** y **clases**. Borrar una materia o una clase exige escribir su nombre y elimina sus datos relacionados.

### 3.2 Captura
- **Grabar:** `grabador/grabar.py` capta solo el audio de Google Chrome, con el micrófono opcional, en un MP3. Cada 2 horas pregunta si se extiende; sin respuesta en 10 minutos, corta. El archivo se sube después desde **Clase diaria**.
- **Importar:** PDF, TXT, MD, MP3, WAV, M4A, OGG, MP4, MKV y WEBM, hasta 2 GB.
- **Enlaces:** los de YouTube (públicos) los lee Gemini sin descargarlos. Otros sitios reconocidos se descargan con yt-dlp.

### 3.3 Procesamiento
Cada envío crea un trabajo en una cola que procesa uno a la vez:

1. Audio y video se transcriben en tu equipo con faster-whisper.
2. De los documentos se extrae el texto. Un PDF sin texto (hasta 20 MB) se envía completo a Gemini.
3. Gemini genera título, apuntes en Markdown, mapas Mermaid y notas, en formato JSON validado.
4. Todo se guarda en una sola operación. Si algo falla, se puede reintentar.

Al añadir material a una clase existente, los apuntes anteriores se integran con lo nuevo.

Los modelos se configuran en `GEMINI_MODELS` y se prueban en orden ante errores 404, 429 o 5xx.

### 3.4 Consulta
- Visor de apuntes, mapas y notas, en español o inglés (interfaz) y modo claro u oscuro.
- Una nota puede convertirse en tarea.
- Exportación a PDF.
- **Resumen en voz:** Gemini escribe un guion corto y Piper lo narra, con pausa, velocidad y descarga en MP3.

### 3.5 Conservación de datos
| Dato | Se conserva |
| --- | --- |
| Apuntes, mapas, notas y tareas | Hasta que los borres |
| Audio y video importados y su transcripción | Unos 30 minutos tras generar los apuntes |
| Documentos originales | Se borra la copia al procesarlos; queda el texto |
| Audio de resúmenes en voz (`data/tts`) | Hasta borrar la clase o materia |
| Grabaciones de `data/audio_temp` | **No se borran solas** |

El borrado ocurre mientras la aplicación está encendida, o al volver a abrirla.

## 4. Herramientas

| Herramienta | Para qué se usa | Licencia | Costo |
| --- | --- | --- | --- |
| Python, FastAPI, Uvicorn | Backend y API | PSF, MIT, BSD | Gratis |
| Pydantic Settings, python-multipart, HTTPX | Configuración, subida y peticiones | MIT, Apache-2.0, BSD | Gratis |
| SQLite | Base de datos | Dominio público | Gratis |
| React, Vite, Tailwind CSS | Interfaz | MIT | Gratis |
| react-markdown, remark-gfm | Mostrar apuntes | MIT | Gratis |
| Mermaid | Mapas conceptuales | MIT | Gratis |
| Nunito (Fontsource) | Tipografía | OFL-1.1 | Gratis |
| Chromium | Generar el PDF | BSD y otras | Gratis |
| Gemini API, google-genai | Apuntes, mapas, notas, guion, YouTube | Servicio de Google; SDK Apache-2.0 | Plan gratuito con límites; de pago opcional |
| faster-whisper, CTranslate2, Whisper | Transcripción local | MIT | Gratis |
| CUDA (cuBLAS, cuDNN) | Aceleración en GPU NVIDIA | Propietaria de NVIDIA | Gratis |
| FFmpeg, PyAV | Lectura de audio y video | LGPL/GPL, BSD | Gratis |
| pypdf | Texto de PDF | BSD | Gratis |
| yt-dlp, Deno | Descarga desde otros sitios | Unlicense, MIT | Gratis |
| Piper (piper-tts) | Voz local | GPL-3.0-or-later | Gratis |
| LAME (lameenc) | Crear MP3 | LGPL-3.0-or-later | Gratis |
| capture-system-or-process-audio, psutil, NumPy | Grabar Chrome | MIT/Apache-2.0, BSD | Gratis |
| pytest | Pruebas | MIT | Gratis |
| Docker Desktop | Contenedores | Términos de Docker | Gratis para uso personal, educativo y empresas pequeñas |
| Git | Control de versiones | GPL-2.0 | Gratis |
| Windows 11, Google Chrome | Entorno del grabador | Propietarias | Según tu licencia de Windows; Chrome gratis |
| Excalidraw | Bocetos | MIT | Gratis |

Cada voz de Piper y cada modelo tienen su propia ficha de licencia: revísala antes de redistribuirlos. Los precios y límites de terceros pueden cambiar.

## 5. Instalación

Requisitos: Windows 11, Docker Desktop con WSL2, Python 3.11 o superior (grabador) y una clave de Gemini. La GPU NVIDIA es opcional.

1. Copia `.env.example` a `.env` y pon tu `GEMINI_API_KEY`.
2. `docker compose up --build -d` (con GPU: añade `-f compose.yaml -f compose.gpu.yaml`).
3. Abre http://127.0.0.1:5173
4. Grabador: crea un entorno en `grabador/.venv`, instala `grabador/requirements.txt` y ejecuta `grabar.py`.

Pruebas: instala `backend/requirements-dev.txt` y ejecuta `python -m pytest` dentro de `backend/`.

## 6. Seguridad y privacidad

- Los puertos se publican solo en `127.0.0.1`; la API valida `Host` y `Origin`. **Aún no hay token de sesión ni usuarios: no la expongas a una red.**
- La clave va en `.env`, fuera de Git.
- Salen de tu equipo: los textos y transcripciones, los PDF sin texto y los enlaces de YouTube (a Google). En el plan gratuito, Google puede usarlos para mejorar sus productos.
- El audio de tus grabaciones se transcribe en local.
- `data/cookies_youtube.txt`, si existe, da acceso a una cuenta: no lo compartas.

## 7. Limitaciones y pendientes

- Repaso general, cuestionario y tablero de tareas.
- Iniciar y detener la grabación desde la aplicación.
- Grabador para Linux, importación de presentaciones, edición de notas y token de sesión.
- La IA puede equivocarse: verifica fechas, fórmulas y avisos.

## 8. Licencia

Código bajo **GPL-3.0-or-later** (archivo `LICENSE`). Consulta también `AVISO-LEGAL.md`.
