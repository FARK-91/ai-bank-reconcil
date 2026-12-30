# Code Review — Historia #2 (`story-02`)

- **Fecha:** 2026-12-22
- **Referencia:** `story/story-02.md` / `implementation/implement-02.md`
- **Pruebas:** `22/22` OK (`python -m unittest discover -s tests -v`, `0.026 s`)
- **Recomendación:** **Ready to commit**

## Blocker
Ninguno. Todos los criterios de aceptación de `story/story-02.md` están cubiertos y las 22 pruebas pasan.

## Suggestion
- **Cobertura unitaria del parser posicional en `tests/test_banesco_parser.py`:** la prueba actual usa `FakePdfPage` sin `extract_words`, por lo que solo ejercita el fallback de `extract_tables()`. La ruta principal de `src/banesco_parser.py` (`_extract_positioned_movements` / `_parse_positioned_panel`, ~100 líneas) no tiene prueba unitaria que la proteja contra regresiones.
- **Protección ante celdas no numéricas en `src/banesco_parser.py`:** `_parse_local_amount` llama a `float(cleaned)` sin `try/except ValueError`. Si en el fallback de tablas aparece una fila con día numérico y texto no numérico en Cargo/Abono/Monto, lanzará `ValueError` y abortará el parser local para todo el PDF.
- **Aislamiento de errores de IA por mensaje en `src/sync.py`:** si `ai_client.extract_movements` lanza `ValueError` (JSON inválido o truncado) en una página de un PDF, la excepción interrumpe el bucle de `sync_banesco_txt` y evita que se procesen los correos siguientes del mismo lote.
- **Bordes IMAP heredados de `story-01` en `src/imap_adapter.py`:** conviene proteger `(data[0] or b"").split()` cuando `search` devuelva `[None]` y manejar `charset`/`latin-1` al decodificar adjuntos `.txt`.

## Looks good
- **Criterios de aceptación y alcance:** PDF multipágina con propagación de período y signos, convivencia con TXT sin regresiones, omisión segura de PDFs ilegibles o sin movimientos, y cero características fuera de alcance.
- **Pruebas:** 22/22 en verde, verificando comportamiento por la interfaz pública con dobles en los bordes.
- **Robustez y seguridad:** `temperature=0`, limpieza de code fences y validación de respuesta en `src/ai_adapter.py` y `src/main.py`; sin credenciales ni secretos hardcodeados.
