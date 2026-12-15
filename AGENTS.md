# AGENTS — Conciliación Bancaria Automatizada (MVP)

## Contexto
Automatización en segundo plano (sin interfaz web propia) para analistas contables y tesoreros. Detecta correos bancarios entrantes de Banesco, Mercantil y Provincial con estados de cuenta adjuntos (TXT o PDF), los transforma a formato Markdown (`.md`), los almacena vectorizados en PostgreSQL como histórico auditable y control de duplicados (base para un futuro chat con IA en el siguiente MVP), extrae los movimientos bancarios mediante IA y los carga en Odoo v18.0 vía XML-RPC como líneas de extracto listas para conciliar.

## Stack tecnológico
- **Lenguaje:** Python 3.12+
- **Correo entrante y notificaciones:** IMAP / SMTP estándar
- **Base de datos vectorial:** PostgreSQL con extensión `pgvector`
- **Conversión y procesamiento IA:** Extracción local para TXT/PDF + API de modelo de IA agnóstica por configuración (extracción de movimientos y embeddings)
- **Integración ERP:** `xmlrpc.client` hacia Odoo v18.0
- **Ejecución / Despliegue:** 100% dockerizado (worker en segundo plano + PostgreSQL con `pgvector`)

## Decisiones costosas de cambiar
- **Multi-moneda:** Aplica (soporte para cuentas en distintas divisas por banco y diario en Odoo).
- **Multi-tenant / multi-organización:** No aplica en el MVP.
- **Modelo de permisos o roles:** No aplica en el MVP.
- **Offline o sincronización:** No aplica en el MVP.

## Metodología
Flujo manual basado en `hola-ai`: `/backlog` → `/story` → `/pair`. No inventar requisitos, priorizar la solución más simple que funcione y detenerse en cada punto de control para aprobación.