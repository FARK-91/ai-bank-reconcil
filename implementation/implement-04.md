# Plan de Pruebas e Implementación — Historia #4

## Historia de referencia

**Historia #4 (`story-04`):** Como analista contable, quiero que el ingreso automático al portal bancario responda las preguntas de seguridad predeterminadas configuradas, para completar la descarga en bancos que exigen esta validación. *(Requiere: #3)*

## Plan de implementación (4 pasos TDD)

1. **Configuración de preguntas de seguridad (`src/main.py`, `.env.example`):** leer `BANESCO_SECURITY_QUESTIONS` (JSON `{"pregunta": "respuesta"}`, opcional con default `{}`), parsearlo de forma segura e inyectarlo como `security_answers` en `BanescoPortalClient`.
2. **Normalización y emparejamiento de preguntas (`src/banesco_portal.py`):** agregar `security_answers=None` al constructor y emparejar cada pregunta mostrada ignorando diferencias de mayúsculas, acentos y espacios sobrantes.
3. **Detección y respuesta en el flujo de login (`src/banesco_portal.py`):** si aparece la pantalla de preguntas de seguridad después del submit inicial, responder una o más preguntas en sus campos de texto estándar y enviar el formulario antes de ir a *Estados de Cuenta*; si no aparece, continuar directo como hoy.
4. **Corte inmediato sin reintentos ante pregunta desconocida o rechazo (`src/banesco_portal.py`):** si alguna pregunta no tiene respuesta configurada o el portal rechaza la validación tras enviar las respuestas, abortar ese intento de inmediato (0 reintentos, sin navegar a *Estados de Cuenta*) y devolver `[]` para proteger la cuenta y mantener operativo el servicio.

## Lista de pruebas aprobada

| # | Prueba | Dónde se prueba | Cobertura |
|---|---|---|---|
| 1 | `test_portal_config_parses_security_questions_from_env` | `tests/test_main.py` (`src/main.py`) | CA1: lee `BANESCO_SECURITY_QUESTIONS` desde entorno (y usa `{}` cuando no está definida) |
| 2 | `test_portal_client_answers_configured_security_questions_and_downloads_pdf` | `tests/test_banesco_portal.py` (`BanescoPortalClient`) | CA1: detecta 1+ preguntas, empareja tolerando mayúsculas/acentos/espacios, completa respuestas y descarga el PDF |
| 3 | `test_portal_client_skips_security_step_when_not_prompted` | `tests/test_banesco_portal.py` (`BanescoPortalClient`) | CA2: si no aparece la pantalla de preguntas, sigue directo a *Estados de Cuenta* y descarga el PDF |
| 4 | `test_portal_client_aborts_without_retry_on_unknown_security_question` | `tests/test_banesco_portal.py` (`BanescoPortalClient`) | CA3: pregunta no configurada → detiene el intento de inmediato sin enviar el formulario ni reintentar y devuelve `[]` |
| 5 | `test_portal_client_aborts_without_retry_when_security_answer_is_rejected` | `tests/test_banesco_portal.py` (`BanescoPortalClient`) | CA3: portal rechaza la respuesta → aborta sin reintentar, no intenta descargar y devuelve `[]` |
| 6 | `test_sync_creates_no_odoo_lines_when_security_validation_fails` | `tests/test_sync.py` (`sync_banesco_txt`) | CA3: si el portal devuelve `[]` por fallo de seguridad, no crea líneas en Odoo y el ciclo sigue operativo |

## Verificaciones manuales

* **VM1 — Ingreso real en BanescOnline Personal con preguntas de seguridad (absorbe VM2 de Historia #3):** con `BANESCO_USE_PORTAL=true` y `BANESCO_SECURITY_QUESTIONS` configurado en `.env`, ejecutar `docker compose run --rm worker python -m src.main --once` y confirmar la descarga del último PDF mensual y la carga de movimientos en Odoo v18.0.
* **VM2 — Selectores reales de la pantalla de preguntas:** validar en el portal real los selectores de contenedor, texto de pregunta, input de respuesta y botón de envío/indicador de rechazo, ajustando `DEFAULT_SELECTORS` si difieren.
