# Plan de Pruebas e Implementación — Historia #5

## Historia de referencia

**Historia #5 (`story-05`):** Como analista contable, quiero que el ingreso automático al portal bancario complete la verificación de doble factor cuando el código llegue por correo o provenga de un token configurado, para descargar estados de cuenta sin intervención manual en esos escenarios. *(Requiere: #3)*

## Plan de implementación (5 pasos TDD)

1. **Configuración de 2FA (`src/main.py`, `.env.example`):** leer `BANESCO_2FA_METHOD` (`email` | `totp` | vacío), `BANESCO_2FA_OTP_SENDER`, `BANESCO_2FA_OTP_SUBJECT`, `BANESCO_2FA_TIMEOUT_SECONDS` (default `90`) y `BANESCO_2FA_TOTP_SECRET`.
2. **Proveedor TOTP (`src/otp_provider.py`):** generar el código vigente desde la semilla configurada con `pyotp` (inyectable para pruebas).
3. **Lectura de código OTP por correo (`src/imap_adapter.py`):** agregar `fetch_otp_code(...)` filtrando mensajes nuevos recibidos tras iniciar el login, remitente/asunto y extrayendo el código numérico (4–8 dígitos) con timeout.
4. **Paso de verificación 2FA en portal (`src/banesco_portal.py`):** detectar la pantalla 2FA (opcional si el portal no la pide), obtener el código según método (`email` o `totp`), enviarlo y abortar de inmediato sin reintentos ante timeout, método no configurado o rechazo.
5. **Integración en `sync` (`tests/test_sync.py`):** confirmar que ante fallo de 2FA no se crean líneas en Odoo y el ciclo sigue operativo.

## Lista de pruebas aprobada

| # | Prueba | Dónde se prueba | Cobertura |
|---|---|---|---|
| 1 | `test_portal_config_parses_2fa_settings_with_default_timeout` | `tests/test_main.py` (`src/main.py`) | CA1/CA2: lee método (`email`/`totp`), filtros OTP, semilla TOTP y timeout default `90s` |
| 2 | `test_totp_provider_generates_current_code_from_secret` | `tests/test_otp_provider.py` (`src/otp_provider.py`) | CA2: genera código vigente válido desde la semilla TOTP |
| 3 | `test_imap_client_extracts_otp_code_from_recent_filtered_message` | `tests/test_imap_adapter.py` (`ImapClient`) | CA1: lee solo mensajes nuevos tras el inicio de login, filtra remitente/asunto y extrae el código |
| 4 | `test_imap_client_returns_none_when_otp_times_out` | `tests/test_imap_adapter.py` (`ImapClient`) | CA3: si no llega el código dentro del timeout devuelve `None` sin bloquear indefinidamente |
| 5 | `test_portal_client_completes_2fa_with_email_otp_and_downloads_pdf` | `tests/test_banesco_portal.py` (`BanescoPortalClient`) | CA1: detecta pantalla 2FA, ingresa OTP por correo y descarga el PDF |
| 6 | `test_portal_client_completes_2fa_with_totp_and_downloads_pdf` | `tests/test_banesco_portal.py` (`BanescoPortalClient`) | CA2: detecta pantalla 2FA, ingresa código TOTP y descarga el PDF |
| 7 | `test_portal_client_skips_2fa_step_when_not_prompted` | `tests/test_banesco_portal.py` (`BanescoPortalClient`) | Plan: conserva intacto el flujo cuando el portal no solicita 2FA |
| 8 | `test_portal_client_aborts_without_retry_on_missing_2fa_config_timeout_or_rejection` | `tests/test_banesco_portal.py` (`BanescoPortalClient`) | CA3: corta sin reintentos ante método no configurado, timeout o código rechazado y devuelve `[]` |
| 9 | `test_sync_creates_no_odoo_lines_when_2fa_fails` | `tests/test_sync.py` (`sync_banesco_txt`) | CA3: no crea líneas en Odoo y el servicio continúa operativo |

## Verificaciones manuales

* **VM1:** Probar el flujo completo en Docker con `BANESCO_2FA_METHOD=totp` (semilla TOTP de prueba) o `BANESCO_2FA_METHOD=email` usando un correo de prueba con OTP en la etiqueta `Conciliacion`.
* **VM2:** Confirmar en el portal real los selectores de la pantalla 2FA (input de código, botón enviar e indicador de error) si el portal llega a solicitarla.
