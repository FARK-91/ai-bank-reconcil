# Code Review — Historia #3 (`story-03`)

- **Fecha:** 2026-12-23
- **Referencia:** `story/story-03.md` / `implementation/implement-03.md`
- **Pruebas:** `27/27` OK (`python -m unittest discover -s tests -v`, `0.036 s`)
- **Recomendación:** **Ready to commit**

## Blocker
Ninguno. Todos los criterios de aceptación de `story/story-03.md` están cubiertos y las 27 pruebas pasan.

## Suggestion
- **Propagar `timeout_ms` a todas las acciones de página en `src/banesco_portal.py`:** actualmente `self._timeout_ms` solo se pasa a `goto` y `expect_download`, mientras `fill` y `click` quedan con el timeout por defecto de Playwright. Llamar a `page.set_default_timeout(self._timeout_ms)` (si existe en el objeto `page`) o pasarlo a cada acción hace consistente el timeout configurado.
- **Validar `download_path` y formato descargado en `src/banesco_portal.py`:** si `download_info.value.path()` devolviera `None` (descarga cancelada/fallida), el `except Exception` actual lo captura, pero un mensaje explícito facilita el diagnóstico en producción. Además, si en algún caso el portal descargara un `.txt`, se enviaría como `pdf_content`.
- **Nombre del parámetro en `src/sync.py`:** el primer parámetro de `sync_banesco_txt` sigue llamándose `imap_client` aunque ahora recibe un origen unificado (IMAP o portal). Renombrarlo a `source` mejorará la legibilidad sin romper llamadas posicionales.

## Looks good
- **Criterios de aceptación y alcance:** switch booleano por entorno (`BANESCO_USE_PORTAL`), enrutamiento limpio entre IMAP y portal sin tocar el portal cuando está en `false`, descarga del último estado de cuenta mensual, integración directa con el pipeline existente (parser local + fallback IA + Odoo) y tolerancia a fallos sin detener el servicio. Sin nada fuera de alcance.
- **Pruebas:** 27/27 en verde, cubriendo flujo feliz del portal, fallos de autenticación/descarga, switch en `false` y `true`, y aislamiento de errores en `sync`.
- **Simplicidad, despliegue y seguridad:** implementación concisa sin sobreingeniería, `Dockerfile` y `requirements.txt` mínimos para Playwright headless, y credenciales exclusivamente por variables de entorno.
