# MEMORY — Conciliación Bancaria Automatizada

Registro histórico de decisiones y estado del trabajo.

---

## Estado actual

🟡 **Fase:** Backlog aprobado — Listo para refinar la Historia #1 con `/story`

---

## Registro de decisiones

### 2026-12-15 — Alcance del MVP y decisiones estructurales

**Contexto:** Se requiere una automatización en segundo plano para conciliar saldos bancarios, comenzando con Banesco, Mercantil y Provincial hacia Odoo v18.0.

**Decisión:**
- Operación en segundo plano sin interfaz web propia; el analista contable/tesorero recibe notificaciones por correo ante éxito o error.
- Conversión de estados de cuenta adjuntos (TXT/PDF) a `.md`, extracción de movimientos por IA y carga como líneas de extracto bancario en el diario correspondiente de Odoo v18.0 vía XML-RPC.
- Persistencia de los `.md` vectorizados en PostgreSQL para histórico auditable y control de duplicados en este MVP (el chat con IA sobre vectores queda para el siguiente MVP).
- **Decisiones costosas aplicables:** Multi-moneda únicamente. Se descartan para el MVP multi-tenant/multi-organización, roles/permisos y operación offline/sync.

---

### 2026-12-15 — Definición del stack tecnológico

**Contexto:** Se requiere un stack estándar, agnóstico al modelo de IA y completamente dockerizable.

**Stack definido:**
| Capa | Tecnología |
|---|---|
| Lenguaje | Python 3.12+ |
| Correo (entrada / notificaciones) | IMAP / SMTP estándar |
| Base de datos vectorial | PostgreSQL + `pgvector` |
| Extracción y procesamiento IA | Extracción local TXT/PDF + API de IA agnóstica por configuración (extracción y embeddings) |
| Integración ERP | `xmlrpc.client` (Odoo v18.0) |
| Contenerización | Docker (worker + PostgreSQL) |

**Razones:**
- Compatibilidad estándar con servidores de correo corporativos, soporte nativo de XML-RPC en Python, persistencia relacional y vectorial unificada en PostgreSQL y portabilidad completa mediante Docker.

---

## Historial de trabajo

| Fecha | Acción | Estado |
|---|---|---|
| 2026-12-15 | Definición de contexto, stack, decisiones costosas y backlog del MVP (9 historias) | Aprobado |
| 2026-12-15 | Creación de `AGENTS.md` y registro inicial en `MEMORY.md` | Completado |