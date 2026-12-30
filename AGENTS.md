AGENTS — Conciliación Bancaria Automatizada (MVP)

Contexto

Automatización en segundo plano (sin interfaz web propia) para analistas contables y tesoreros. Obtiene estados de cuenta (TXT o PDF) de Banesco, Mercantil y Provincial mediante un switch booleano configurable por banco:

Alternativa 1 (switch = true): Descarga programada desde el portal web del banco mediante automatización headless, cubriendo credenciales, preguntas de seguridad predeterminadas y doble factor de autenticación (2FA por correo, token TOTP o SMS).

Alternativa 2 (switch = false): Recepción de estados de cuenta enviados por un humano a una bandeja de correo configurada.

Los estados de cuenta obtenidos se transforman a formato Markdown (.md), se almacenan vectorizados en PostgreSQL como histórico auditable y control de duplicados (base para un futuro chat con IA en el siguiente MVP), se procesan con IA para extraer movimientos estructurados y se cargan en Odoo v18.0 vía XML-RPC como líneas de extracto listas para conciliar.

Stack tecnológico

Lenguaje: Python 3.12+

Automatización de portales web: Playwright para Python (modo headless)

Manejo de 2FA / Preguntas de seguridad: Lectura IMAP (códigos por correo), pyotp (tokens basados en semilla TOTP) y webhook ligero / reenvío a correo (códigos SMS o tokens dinámicos externos), más configuración segura de respuestas predeterminadas

Correo entrante y notificaciones: IMAP / SMTP estándar

Base de datos vectorial: PostgreSQL con extensión pgvector

Conversión y procesamiento IA: Extracción local para TXT/PDF + API de modelo de IA agnóstica por configuración (extracción de movimientos y embeddings)

Integración ERP: xmlrpc.client hacia Odoo v18.0

Ejecución / Despliegue: 100% dockerizado (worker en segundo plano con Playwright + PostgreSQL con pgvector)

Decisiones costosas de cambiar

Multi-moneda: Aplica (soporte para cuentas en distintas divisas por banco y diario en Odoo).

Multi-tenant / multi-organización: No aplica en el MVP.

Modelo de permisos o roles: No aplica en el MVP.

Offline o sincronización: No aplica en el MVP.

Regla de arquitectura obligatoria — Puertos Puros (Preparación Core Protegido)

Toda la lógica de alto valor (*core*) debe vivir desacoplada detrás de interfaces/puertos puros en Python que reciban y devuelvan **únicamente modelos Pydantic**, sin importar drivers de base de datos, sesiones SQL ni clientes ERP dentro de esos módulos.

Aplicación en este repositorio (Track A — MVP 1 Ingesta):
- Continuar sin interrupción con el cierre de la Historia #4 (BanescOnline).
- Una vez cerrada la Historia #4, encapsular los parsers locales de extractos (ej. `parse_banesco_pdf_movements`), la generación de Markdown y el fallback de IA detrás del puerto puro `StatementExtractionPort`.
- Criterio de verificación en `/code-review`: ningún archivo dentro de los módulos *core* (`core_parsing`, `core_reconciliation`, `core_agent`) puede importar `psycopg`, `sqlalchemy`, `xmlrpc` ni `playwright`.

Metodología

Flujo manual basado en hola-ai: /backlog → /story → /pair. No inventar requisitos, priorizar la solución más simple que funcione y detenerse en cada punto de control para aprobación.

- **Registro obligatorio de revisiones (`/code-review`):** guardar cada revisión dentro del directorio `code-review/` con el nombre `review-XX.md` correspondiente a su implementación (`implementation/implement-XX.md`) y su historia (`story/story-XX.md`).