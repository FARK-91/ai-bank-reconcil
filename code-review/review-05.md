# Code Review — Historia #5 (`story-05`)

- **Fecha:** 2026-12-30
- **Referencia:** `story/story-05.md` / `implementation/implement-05.md`
- **Pruebas:** `46/46` OK (`python -m unittest discover -s tests -v`, `0.067 s`)
- **Recomendación:** **Ready to commit**

## Blocker
Ninguno. Todos los criterios de aceptación de `story/story-05.md` están cubiertos y las 46 pruebas unitarias pasan.

## Suggestion
- **Bordes en `fetch_otp_code` en `src/imap_adapter.py`:**
  - Usar `(data[0] or b"").split()` para evitar `AttributeError` si el servidor IMAP devuelve `[None]` cuando no hay correos `UNSEEN`.
  - Si un correo trae una cabecera `Date` sin zona horaria (`sent_at.tzinfo is None`), la comparación `sent_at < since_timestamp` lanzará `TypeError` contra un `since_timestamp` en UTC.
  - `OTP_CODE_PATTERN` (`\b(\d{4,8})\b`) coincide con el primer número de 4 a 8 dígitos del cuerpo; si el correo incluye años o referencias numéricas antes del código (sobre todo en HTML), conviene priorizar texto plano o afinar el patrón cuando se pruebe con correos reales.
- **Warning de `pyotp` en pruebas:** `src/otp_provider.py` emite `InsecureSecretWarning` durante `test_portal_client_completes_2fa_with_totp_and_downloads_pdf` porque la semilla de prueba es de 80 bits. Usar una semilla Base32 de al menos 128 bits en la prueba mantiene la salida limpia.
- **Marca temporal de inicio en `src/main.py`:** `started_at` se captura al construir el cliente (no al iniciar el ingreso). Para `run_once()` funciona bien porque se crea uno por ciclo, pero si el cliente se reutiliza en el futuro conviene capturar la marca al ejecutar `fetch_new_messages`.

## Looks good
- **Criterios de aceptación y alcance:** cubre 2FA por correo sobre la misma bandeja IMAP configurada, 2FA por TOTP con `pyotp`, y detención inmediata sin reintentos ante falta de configuración, timeout o rechazo del código. Nada fuera de alcance (sin SMS/webhook ni push).
- **Pruebas:** 46/46 en verde, cubriendo ambos métodos de 2FA, escenarios de error y no creación de líneas en Odoo.
- **Simplicidad y seguridad:** cambios mínimos y legibles en `src/otp_provider.py`, `src/imap_adapter.py`, `src/banesco_portal.py` y `src/main.py`; secretos y filtros exclusivamente por variables de entorno (`.env.example`).
