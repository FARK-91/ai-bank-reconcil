MEMORY — Conciliación Bancaria Automatizada

Registro histórico de decisiones y estado del trabajo.

Estado actual

🟡 Fase: Nuevo Backlog aprobado (13 historias) — Listo para refinar la nueva Historia #1 con /story

Registro de decisiones

2026-12-18 — Cambio de alcance: Doble vía de obtención (Portal Web + Correo) y soporte 2FA

Contexto: Banesco no envía estados de cuenta automáticamente por correo electrónico. Se requiere que todos los bancos del MVP (Banesco, Mercantil y Provincial) soporten dos vías de ingreso controladas por un switch booleano por banco, contemplando las validaciones de seguridad de los portales bancarios.

Opciones evaluadas:

Switch global único vs. switch independiente por banco.

Credenciales estáticas únicamente vs. soporte completo en MVP para preguntas predeterminadas y 2FA (correo, token, SMS).

Decisión:

Implementar un switch booleano por banco (con valor por defecto configurable):

true (Alternativa 1): ejecución periódica programada donde el agente ingresa al portal web del banco y descarga el estado de cuenta.

false (Alternativa 2): un humano envía el estado de cuenta a la bandeja de correo configurada y la llegada del correo dispara la automatización.

Cubrir en el MVP los desafíos de autenticación en portales: preguntas de seguridad predeterminadas y 2FA mediante lectura IMAP (correo), pyotp (token TOTP) y webhook ligero / reenvío a bandeja (SMS).

Ampliar el stack dockerizado incorporando Playwright (Python headless), pyotp y un receptor ligero para códigos SMS/externos.

Reestructurar el backlog de 9 a 13 historias verticales, iniciando el walking skeleton (Historia #1) con el flujo por bandeja de correo enviado por un humano para Banesco en TXT (switch = false).

2026-12-15 — Alcance inicial del MVP y decisiones estructurales

Contexto: Automatización en segundo plano para conciliar saldos bancarios de Banesco, Mercantil y Provincial hacia Odoo v18.0.

Decisión:

Operación en segundo plano sin interfaz web propia; notificaciones por correo ante éxito o error.

Conversión de estados de cuenta (TXT/PDF) a .md, extracción de movimientos por IA y carga como líneas de extracto bancario en Odoo v18.0 vía XML-RPC.

Persistencia de los .md vectorizados en PostgreSQL (pgvector) para histórico auditable y control de duplicados en este MVP (chat con IA reservado para el siguiente MVP).

Decisiones costosas aplicables: Multi-moneda únicamente.

2026-12-15 — Definición del stack tecnológico (actualizado el 2026-12-18)

Stack vigente:

Capa

Tecnología

Lenguaje

Python 3.12+

Automatización Web (Portales)

Playwright (headless)

Autenticación 2FA / Seguridad

IMAP (OTP correo), pyotp (TOTP), webhook ligero / reenvío correo (SMS)

Correo (entrada / notificaciones)

IMAP / SMTP estándar

Base de datos vectorial

PostgreSQL + pgvector

Extracción y procesamiento IA

Extracción local TXT/PDF + API de IA agnóstica por configuración

Integración ERP

xmlrpc.client (Odoo v18.0)

Contenerización

Docker (worker con Playwright + PostgreSQL)

Historial de trabajo

Fecha

Acción

Estado

2026-12-15

Definición inicial de contexto, stack y primer backlog (9 historias)

Reemplazado por cambio de alcance

2026-12-18

Pausa en /pair antes de escribir código por cambio de alcance (portales web + switch + 2FA)

Completado

2026-12-18

Aprobación del nuevo backlog (13 historias) y actualización de AGENTS.md, MEMORY.md y BACKLOG.md

Aprobado