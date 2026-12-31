# Code Review — Historia #4 (`story-04` / `implement-04`)

**Fecha:** 2026-12-31
**Alcance:** [story-04.md](file:///C:/Users/renif/Desktop/develop/ai-bank-reconcil/story/story-04.md), [implement-04.md](file:///C:/Users/renif/Desktop/develop/ai-bank-reconcil/implementation/implement-04.md), [banesco_portal.py](file:///C:/Users/renif/Desktop/develop/ai-bank-reconcil/src/banesco_portal.py), [main.py](file:///C:/Users/renif/Desktop/develop/ai-bank-reconcil/src/main.py), [test_banesco_portal.py](file:///C:/Users/renif/Desktop/develop/ai-bank-reconcil/tests/test_banesco_portal.py), [test_main.py](file:///C:/Users/renif/Desktop/develop/ai-bank-reconcil/tests/test_main.py) y verificación de Puertos Puros en `src/core_parsing/`.

## Verificación de Puertos Puros (`AGENTS.md`)

- **Estado:** ✅ Cumple.
- Módulos revisados: `src/core_parsing/__init__.py`, `models.py`, `port.py`, `service.py`.
- Ningún archivo dentro de `src/core_parsing/` importa `psycopg`, `sqlalchemy`, `xmlrpc` ni `playwright`.
- `StatementExtractionPort.extract()` recibe `StatementExtractionRequest` y devuelve `StatementExtractionResult` (modelos Pydantic).

## Hallazgos

### Blocker

- Ninguno en el código revisado.
- *Nota de entorno:* `python.exe` no estuvo accesible desde el sandbox para re-ejecutar `python -m unittest discover -s tests -v` en esta sesión (última línea base registrada en `MEMORY.md`: `46/46` en verde).

### Suggestion

1. **Test duplicado en [test_banesco_portal.py](file:///C:/Users/renif/Desktop/develop/ai-bank-reconcil/tests/test_banesco_portal.py#L334-L413):** `test_portal_client_skips_2fa_step_when_not_prompted` está definido dos veces (línea 334 y línea 390), por lo que el segundo sobrescribe al primero. Conviene eliminar el duplicado en la próxima limpieza.
2. **Validación defensiva en [banesco_portal.py](file:///C:/Users/renif/Desktop/develop/ai-bank-reconcil/src/banesco_portal.py#L84-L98):** en `_answer_security_questions`, el chequeo de error `page.locator(self._selectors["security_error"]).count()` ocurre inmediatamente después de `_click(...)`; cuando se ejecute contra el portal real (VM1/VM2), conviene asegurar que espere la respuesta de red o navegación antes de evaluar `#Informacion1_lblTitulo` si el portal demora en renderizar el error.

### Looks good

- **CA1 (Configuración y respuesta de preguntas):** `parse_security_questions()` en [main.py](file:///C:/Users/renif/Desktop/develop/ai-bank-reconcil/src/main.py#L77-L84) parsea `BANESCO_SECURITY_QUESTIONS` con default `{}` y valida que sea un objeto JSON; `_normalize_question()` normaliza mayúsculas, acentos (NFKD) y espacios; `_answer_security_questions()` completa cada respuesta y envía el formulario.
- **CA2 (Omisión cuando no se solicitan):** si `labels.count() == 0`, `_answer_security_questions()` retorna sin pasos adicionales y continúa hacia la descarga del PDF.
- **CA3 (Corte inmediato sin reintentos):** ante pregunta no configurada (`KeyError` antes de enviar) o rechazo del portal (`RuntimeError`), `fetch_new_messages()` captura el error, registra el mensaje y devuelve `[]` con 0 reintentos, sin crear líneas en Odoo.
- **Seguridad y configuración:** no hay credenciales ni respuestas hardcodeadas; todo se inyecta desde variables de entorno.
- **Puertos Puros:** `src/core_parsing/` está completamente desacoplado de drivers de BD, ERP y Playwright.

## Recomendación

**Ready to commit** (con la verificación manual pendiente en contenedor Docker para correr la suite si se desea confirmar en verde fuera del sandbox).
