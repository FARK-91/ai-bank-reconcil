# Plan de Pruebas e Implementación — Historia #3

## Historia de referencia

**Historia #3 (`story-03`):** Como analista contable, quiero activar o desactivar mediante un switch por banco la descarga programada del estado de cuenta desde el portal web en lugar de la recepción por correo (iniciando con Banesco), para elegir entre extracción automática en portal o envío manual por bandeja. *(Requiere: #1)*

## Plan de implementación (5 pasos TDD)

1. **Enrutador por switch (`src/main.py`, `.env.example`):** leer `BANESCO_USE_PORTAL` (default `false`), seleccionar `BanescoPortalClient` cuando es `true` o `ImapClient` cuando es `false`.
2. **Contrato unificado en `sync` (`src/sync.py`):** asegurar que `sync_banesco_txt` procese el PDF descargado desde un origen de portal con el mismo pipeline (parser local Banesco primero + fallback IA + Odoo v18.0) y maneje errores del origen sin detener el ciclo.
3. **Adaptador de portal BanescOnline Personal (`src/banesco_portal.py`):** implementar `BanescoPortalClient` con Playwright (inyectable para pruebas) cubriendo login básico (usuario/contraseña), navegación a estados de cuenta y descarga del último período mensual disponible como `[{"pdf_content": bytes}]`.
4. **Resiliencia en portal (`src/banesco_portal.py`):** capturar fallos de conexión, credenciales inválidas o ausencia de estado de cuenta disponible devolviendo `[]` sin lanzar excepciones no controladas.
5. **Entorno Docker con Playwright (`requirements.txt`, `Dockerfile`):** agregar `playwright` e instalar Chromium headless en el contenedor (previa aprobación explícita).

## Lista de pruebas aprobada

| # | Prueba | Dónde se prueba | Cobertura |
|---|---|---|---|
| 1 | `test_switch_false_uses_imap_and_never_touches_portal` | `tests/test_main.py` (`src/main.py`) | CA2: con switch desactivado no intenta entrar al portal y mantiene intacto el flujo IMAP |
| 2 | `test_switch_true_uses_portal_and_loads_movements_into_odoo` | `tests/test_sync.py` (`sync_banesco_txt`) | CA1: con switch activado descarga PDF desde portal, extrae movimientos (parser local/IA) y crea líneas en Odoo |
| 3 | `test_portal_client_logs_in_and_downloads_latest_monthly_statement_pdf` | `tests/test_banesco_portal.py` (`BanescoPortalClient`) | CA1: login básico usuario/contraseña y descarga del último estado de cuenta mensual |
| 4 | `test_portal_client_returns_empty_on_auth_failure_or_missing_statement` | `tests/test_banesco_portal.py` (`BanescoPortalClient`) | CA3: ante fallo de acceso/autenticación o sin extracto disponible devuelve `[]` |
| 5 | `test_sync_skips_odoo_and_keeps_running_when_portal_fails_or_is_empty` | `tests/test_sync.py` (`sync_banesco_txt`) | CA3: no crea líneas en Odoo y el ciclo sigue operativo |

## Verificaciones manuales (ajustadas por seguridad)

* **VM1 (activa en Historia #3):** ✅ **Aprobada (2026-12-23)** — Con `BANESCO_USE_PORTAL=false`, `docker compose run --rm worker python -m src.main --once` conectó a IMAP (`Conciliacion`) y Odoo sin abrir navegador ni tocar el portal (`exit code 0`).
* **VM2 (diferida a Historia #4):** El ingreso real a BanescOnline Personal requiere preguntas de seguridad; se validará en vivo al completar la Historia #4.
* **VM3 (prueba segura sin riesgo de bloqueo):** ✅ **Aprobada (2026-12-23)** — Con `BANESCO_USE_PORTAL=true` y `BANESCO_PORTAL_URL=https://localhost:1`, Chromium headless capturó `net::ERR_UNSAFE_PORT`, creó `0` líneas en Odoo y finalizó con `exit code 0` sin tocar IMAP ni arriesgar bloqueo de cuenta.
