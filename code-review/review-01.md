# Code Review — Historia #1 (`story-01`)

- **Fecha:** 2026-12-21
- **Referencia:** `story/story-01.md` / `implementation/implement-01.md`
- **Pruebas:** `8/8` OK (`python -m unittest discover -s tests -v`, `0.013 s`)
- **Recomendación:** **Ready to commit**

## Blocker
Ninguno en el alcance actual de `src/` y `tests/`.

> **Nota de alcance de la historia:** el plan de `story/story-01.md` incluye la configuración del servicio contenedorizado en segundo plano (variables de entorno, punto de entrada y Docker). Aún falta esa capa para completar la verificación manual de la historia, pero el código revisado en `src/` y `tests/` no tiene bloqueadores.

## Suggestion
- **Decodificación de adjuntos TXT en `src/imap_adapter.py`:** `.decode("utf-8")` fallará con `UnicodeDecodeError` si Banesco genera el TXT en `latin-1`/`cp1252` (frecuente en extractos bancarios con acentos o `ñ`), y fallará con `AttributeError` si `get_payload(decode=True)` devuelve `None`. Conviene validar `payload is not None` y respetar `part.get_content_charset()` con fallback a `utf-8` / `latin-1`.
- **Bandeja sin mensajes nuevos en `src/imap_adapter.py`:** algunos servidores IMAP devuelven `data = [None]` cuando no hay correos `UNSEEN`. Usar `(data[0] or b"").split()` evita un `AttributeError`.
- **TXT solo con espacios en blanco en `src/sync.py`:** cambiar `if not txt_content:` por `if not txt_content or not txt_content.strip():` evita enviar un bloque Markdown vacío a la IA.
- **Respuestas JSON envueltas en fences en `src/ai_adapter.py`:** muchos modelos devuelven ```` ```json ... ``` ```` aunque se les pida solo JSON, lo que romperá `json.loads(raw_response)`. Limpiar delimitadores de bloque antes de parsear hace el adaptador más resiliente en la prueba manual.

## Looks good
- **Criterios de aceptación y alcance:** los 3 criterios de `story/story-01.md` están cubiertos y no se agregó nada fuera de alcance.
- **Pruebas:** las 8 pruebas aprobadas están implementadas en `tests/`, prueban comportamiento por la interfaz pública con dobles en los bordes y pasan todas.
- **Simplicidad y seguridad:** flujo lineal, sin código muerto ni abstracciones prematuras, y sin credenciales hardcodeadas en `src/`.
