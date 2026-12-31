# MEMORY — Conciliación Bancaria Automatizada

Registro histórico de decisiones y estado del trabajo.

## Estado actual

🟢 Fase: Línea base `v0.1.0` congelada/lista, `BACKLOG.md` actualizado a 15 historias y **Historia #14 (`story-14.md`) refinada y aprobada en `/story`** — Listo para iniciar `/pair` sobre Historia #14 (o `/story` sobre Historia #15 si se decide refinar Mercantil antes de implementar)

## Registro de decisiones

### 2026-12-31 — Congelación `v0.1.0`, alcance UAT `v0.2.0` y hallazgos de PDFs (Banesco Empresas y Mercantil)

**Contexto:** Con la extracción y carga en Odoo v18.0 operativa para Banesco, se acordó versionar la línea base actual (`v0.1.0`) y preparar una versión UAT (`v0.2.0`) que incorpore el nuevo formato de Banesco Empresas y Banco Mercantil. Se analizaron muestras reales en PDF de ambos bancos.

**Decisión:**

* **Versionamiento:**
  * `v0.1.0`: línea base actual (Historias `#1–#5` + `StatementExtractionPort` + `46/46` pruebas en verde).
  * `v0.2.0` (UAT): exclusivamente recepción por bandeja de correo (**`switch = false`** para Banesco y Mercantil), cubriendo Historias **`#14`** (Banesco Empresas PDF) y **`#15`** (Mercantil PDF). El código del portal web de Banesco permanece intacto pero desactivado en UAT.
  * `v0.3.0+` (Post-UAT): Historias `#6–#13` (2FA SMS, portal Mercantil `#7`, Provincial `#8`, multimoneda `#9`, `pgvector`/deduplicación `#10–#11` y notificaciones `#12–#13`).
* **Enrutamiento de diarios en UAT:** Única bandeja IMAP con detección automática de banco/formato por contenido dentro de `src/core_parsing/`:
  * Banesco Personal y Banesco Empresas → `ODOO_BANESCO_JOURNAL_ID` (mismo diario).
  * Banco Mercantil → `ODOO_MERCANTIL_JOURNAL_ID` (diario dedicado).
* **Backlog actualizado (15 historias):** Se agregaron `#14` y `#15` y se ajustó `#7` para acotarla al switch de descarga desde el portal web de Mercantil (`Requiere: #3, #15`).
* **Validación de continuidad de saldos (Historia #14):** Al no contar Banesco Empresas con tabla de resumen ni contador total, se aprobó verificar matemáticamente la continuidad del saldo entre filas consecutivas en la extracción local, disparando fallback IA u omitiendo el archivo si no se preserva la integridad.
* **Hallazgos técnicos de los PDFs de muestra (para `/story` y `/pair` en `src/core_parsing/`):**
  * **Banesco Empresas (`BanescOnline Empresa`, 17 págs.):** tabla de 1 columna sin encabezado repetido tras la página 1 (`Fecha`, `Referencia`, `Descripción`, `Monto`, `Saldo`, `Tipo de Movimiento`); fechas completas en texto español (`1 de diciembre de 2026`); montos locales sin signo donde `Tipo de Movimiento` (`Nota de Débito` / `Nota de Crédito`) define el signo; descripciones multilínea que pueden continuar en la página siguiente; sin número de cuenta ni divisa explícita en el cuerpo; referencias repetidas entre transferencia y comisión el mismo día.
  * **Mercantil Empresa (`Detalle de movimiento`, 10 págs.):** encabezado con `Mercantil`, `Empresa`, número de cuenta de 20 dígitos y bloque de saldos (`Disponible`, `Diferido`, `Bloqueado`, `Total`); tabla en todas las páginas con `Fecha` (`DD/MM/YYYY`), `Número de referencia`, `Descripción`, `Egreso (Bs.)` (negativo), `Ingreso (Bs.)` y `Saldo (Bs.)`; excluir filas no transaccionales `Saldo inicial` (pág. 1) y `Saldo final` (pág. 10); pie con contador de control (`175 de 175` → 173 movimientos reales).

### 2026-12-30 — Registro de revisiones en `code-review/`

**Contexto:** Mantener trazabilidad de los resultados de `/code-review` alineada con `story/` e `implementation/`.

**Decisión:**

* Guardar cada revisión de `/code-review` en el directorio `code-review/` como `review-XX.md`, correspondiente a `implementation/implement-XX.md` y `story/story-XX.md`.
* Se crearon `code-review/review-01.md`, `review-02.md`, `review-03.md` y `review-05.md` con las revisiones realizadas.
* Regla registrada en `AGENTS.md`.

### 2026-12-30 — Regla de arquitectura obligatoria: Puertos Puros (Preparación Core Protegido)

**Contexto:** Se levanta la pausa de Track A y Track B. Ambos MVPs se desplegarán en servidores propios con Docker sin cambiar alcance, cronograma ni backlog. Tras culminar ambos MVPs, la lógica *core* migrará a una arquitectura protegida (**Stateless Core API + Edge Ligero**, documentada en `plan-tesoreria-protegido.md`).

**Decisión (aplicación Track A — MVP 1 Ingesta):**

* Toda lógica de alto valor (*core*) debe vivir detrás de puertos puros en Python que reciban y devuelvan **únicamente modelos Pydantic**.
* Continuar sin interrupción con el cierre de la Historia #4 (BanescOnline).
* Una vez cerrada la Historia #4, encapsular los parsers locales (`parse_banesco_pdf_movements`), la generación de Markdown y el fallback de IA detrás del puerto puro `StatementExtractionPort`.
* **Criterio para `/code-review`:** ningún archivo en `core_parsing`, `core_reconciliation` o `core_agent` puede importar `psycopg`, `sqlalchemy`, `xmlrpc` ni `playwright`.

### 2026-12-30 — Gobernanza Gate 0 y repositorio `treasury-contracts` (`validacion-track-a.md`)

**Contexto:** Project Management formalizó la coordinación operativa con Track B (MVP 2) mediante `validacion-track-a.md`, definiendo cómo congelar el contrato compartido sin frenar la Historia #4 ni el backlog actual de 13 historias.

**Decisiones clave para futuras historias (#9, #10 y #11):**

* **Repositorio compartido ultraliviano `treasury-contracts`:** paquete Python mínimo (solo **Pydantic**, sin lógica de negocio ni dependencias pesadas) instalado por tag de Git (`v1.0.0`) que contendrá `CONTRACT-GATE0.md`, `sql/ingestion_v1.sql`, `models.py` (`BankMovementContract`, `StatementDocContract`) y `hashing.py` (`compute_dedup_hash()`).
* **Flujo Contract-First (sin bloquear Track A):** Track B redactará el PR inicial dentro de su Historia #1; Track A realizará revisión técnica obligatoria (30–45 min) y PM congelará `v1.0.0`. Track A adoptará el paquete recién al iniciar las Historias `#9`, `#10` y `#11`.
* **Propiedad estricta en PostgreSQL (`pgvector`):**
  * Esquema **`ingestion`** (propiedad de Track A, rol `svc_ingestion`, migraciones `alembic_version_ingestion`): tablas `bank_movements`, `statement_documents` (`.md` + embeddings), `bank_accounts` y `sync_runs`. Track B solo tendrá `SELECT`.
  * Esquema **`reconciliation`**: privado de Track B.
* **5 puntos críticos que Track A debe validar en el PR de `treasury-contracts`:**
  1. Tipo y captura de `erp_statement_line_id` (ID retornado por `account.bank.statement.line` vía XML-RPC).
  2. Formato de `bank_account_number` y `currency` (Historia #9).
  3. Estructura del `.md` completo y dimensión de embeddings en `pgvector` (Historia #10).
  4. Regla determinística de `compute_dedup_hash()` en `hashing.py` (Historia #11), contemplando referencias repetidas el mismo día (pagos móviles/comisiones o `00000000000`).
  5. Precisión decimal (`NUMERIC(18,2)`) y convención de signos (cargos negativos / abonos positivos).
* **Aislamiento en Odoo Staging:** Track A deberá confirmar su diario bancario exclusivo para pruebas de ingesta, separado del diario de conciliación de Track B.

### 2026-12-29 — Arranque en paralelo del Track B (MVP 2: Webapp + Agente IA de Conciliación) y alineación con Track A (MVP 1)

**Contexto:** Se inicia en paralelo un segundo frente con equipo dedicado (**Track B / MVP 2**) para construir una Webapp con Agente de IA conectado por API Token que permitirá al área de tesorería visualizar movimientos bancarios, facturas/documentos fiscales y pagos registrados, recibir la alternativa más probable de conciliación y ejecutar la conciliación definitiva directamente en el ERP (iniciando con Odoo v18.0 bajo una arquitectura agnóstica y parametrizable para futuros ERPs). Ver especificación completa en `plan-tesoreria.md`.

**Impacto sobre el equipo de MVP 1 (Track A):**

* **Alcance sin cambios y cero bloqueos:** El backlog actual del MVP 1 **se mantiene intacto y continúa sin interrupciones ni bloqueos**. Track B trabajará desacoplado usando *seeds* de prueba y diarios separados en Odoo Staging hasta los puntos de integración acordados.
* **Puntos de convergencia (Contract-First — Gate 0):** Para integrar ambos frentes sin retrabajo cuando Track A cierre las Historias `#9`, `#10` y `#11`, ambos equipos acordarán un contrato mínimo en PostgreSQL (esquemas separados `ingestion.*` vs. `reconciliation.*`).

### 2026-12-29 — Hallazgos reales del login de BanescOnline Personal (Historia #4, VM2 parcial)

**Contexto:** Inspección segura (sin envío de credenciales) del portal real `https://www.banesconline.com/mantis/Website/Login.aspx` desde navegador y Chromium headless en Docker.

**Hallazgos confirmados:**

* **Sin bloqueo anti-bot en pantalla de login:** Chromium headless cargó el portal correctamente.
* **Iframe obligatorio:** todo el flujo de autenticación vive dentro de `<iframe id="ctl00_cp_frmAplicacion">`.
* **Login multipaso:** `#txtUsuario` + `#bAceptar` → preguntas de seguridad (`#lblPrimeraP/#lblSegundaP`, `#txtPrimeraR/#txtSegundaR`, `#bAceptar`) → `#txtClave` + `#bAceptar` → descarga (`#m_11` → `Consultar.aspx` → `#ctl00_cp_wz_ddlmes` → `#ctl00_cp_wz_btnNext`).

### 2026-12-22 — Estrategia híbrida de extracción: parser local primero + fallback IA (todos los bancos)

**Contexto:** En la verificación real de VM1 (PDF de 3 páginas de Banesco, 251 movimientos), enviar el extracto directamente a modelos gratuitos de IA resultó lento, propenso a `HTTP 429` y con pérdida silenciosa de filas (208/251). El parser determinístico local por coordenadas (`parse_banesco_pdf_movements`) extrajo 251/251 movimientos en `0.409 s` con exactitud al céntimo (`216` cargos por `-2.436.207,38` y `35` abonos por `+1.973.057,29`).

**Decisión:**

* Aplicar la misma dinámica para todos los bancos que se agreguen (Banesco, Mercantil, Provincial y futuros):
  1. **Parser local determinístico primero:** procesar cada formato conocido localmente en Python (`pdfplumber` / parsing nativo) para máxima velocidad, cero errores `429` y 100% de exactitud.
  2. **IA como fallback ante cambios de formato:** si un banco cambia su plantilla sin avisar o llega un formato no reconocido (el parser local devuelve `[]` o falla), la IA interviene como respaldo para procesar el extracto y servir de insumo para adaptar/actualizar el parser local al nuevo formato.
  3. **Histórico en Markdown intacto:** al implementar las Historias #10 y #11 (`pgvector`), el `.md` completo debe generarse y persistirse igualmente aunque la extracción hacia Odoo se haya resuelto con el parser local.

### 2026-12-21 — Formato real de Banesco (PDF) y hallazgos del extracto de muestra

**Contexto:** Con la Historia #1 ya implementada sobre flujo TXT, se confirma que Banesco entrega su estado de cuenta financiero real en formato PDF y no en TXT. Se revisó un extracto real de muestra (3 páginas, 251 movimientos) para evaluar impacto sobre el análisis previo.

**Decisión:**

* Conservar intacta la Historia #1 (flujo TXT) como cobertura reutilizable para otros bancos que exporten en texto plano.
* Abordar la extracción de estados de cuenta PDF de Banesco directamente en la Historia #2 (`Requiere: #1`).

### 2026-12-21 — Decisiones técnicas de la Historia #1 (Banesco TXT → Odoo v18.0)

**Contexto:** Implementación del walking skeleton (Historia #1) bajo `/pair` sin código previo.

**Decisión:**

* Usar únicamente la librería estándar de Python 3.12 (0 dependencias externas en Historia #1: `imaplib`, `email.policy`, `json`, `urllib.request`, `xmlrpc.client`) y `unittest` para la suite unitaria.
* Alinear el contrato de movimientos extraídos directamente a los campos nativos de `account.bank.statement.line` en Odoo v18.0 (`date`, `ref`, `payment_ref`, `amount`).
* Diseñar adaptadores con inyección de dependencias (`ImapClient`, `AiClient`, `OdooClient`) y un punto de entrada `src/main.py` con soporte `--once` para verificación manual en Docker.
* Crear la skill `/code-review` en `.agents/skills/code-review/SKILL.md` para revisiones en contexto limpio antes de commitear.

### 2026-12-18 — Cambio de alcance: Doble vía de obtención (Portal Web + Correo) y soporte 2FA

**Contexto:** Banesco no envía estados de cuenta automáticamente por correo electrónico. Se requiere que todos los bancos del MVP (Banesco, Mercantil y Provincial) soporten dos vías de ingreso controladas por un switch booleano por banco, contemplando las validaciones de seguridad de los portales bancarios.

**Decisión:**

* Implementar un switch booleano por banco (`true` = descarga programada en portal web con Playwright; `false` = envío manual a bandeja IMAP).
* Cubrir en el MVP preguntas de seguridad predeterminadas y 2FA (IMAP, `pyotp`, webhook ligero / reenvío a bandeja para SMS).

### 2026-12-15 — Alcance inicial del MVP, decisiones estructurales y stack tecnológico

**Stack vigente:**

| Capa | Tecnología |
| ----- | ----- |
| Lenguaje | Python 3.12+ |
| Automatización Web (Portales) | Playwright (headless) |
| Autenticación 2FA / Seguridad | IMAP (OTP correo), `pyotp` (TOTP), webhook ligero / reenvío correo (SMS) |
| Correo (entrada / notificaciones) | IMAP / SMTP estándar |
| Base de datos vectorial | PostgreSQL + `pgvector` |
| Extracción y procesamiento IA | Extracción local TXT/PDF (`pdfplumber`) + Pydantic (Puertos Puros) + API de IA agnóstica |
| Integración ERP | `xmlrpc.client` (Odoo v18.0) |
| Contenerización | Docker (worker con Playwright + PostgreSQL) |

## Historial de trabajo

| Fecha | Acción | Estado |
| ----- | ----- | ----- |
| 2026-12-15 | Definición inicial de contexto, stack y primer backlog (9 historias) | Reemplazado por cambio de alcance |
| 2026-12-18 | Pausa en `/pair` antes de escribir código por cambio de alcance (portales web + switch + 2FA) | Completado |
| 2026-12-18 | Aprobación del nuevo backlog (13 historias) y actualización de `AGENTS.md`, `MEMORY.md` y `BACKLOG.md` | Aprobado |
| 2026-12-21 | Implementación TDD (`/pair`) de Historia #1 (Banesco TXT → Markdown → IA → Odoo v18.0), refactor de integración Markdown, skill `/code-review` (`Ready to commit`) y entorno Docker | Completado |
| 2026-12-21 | Registro de aclaración de formato real de Banesco (PDF), preservación de flujo TXT y hallazgos técnicos para Historias #2, #9 y #11 | Registrado |
| 2026-12-22 | Historia #2 cerrada: `parse_banesco_pdf_movements` local por coordenadas con fallback a IA (22/22 pruebas en verde), verificación real VM1 (`251/251` en `0.409 s`) | Completado |
| 2026-12-23 | Historia #3 cerrada: switch `BANESCO_USE_PORTAL`, `BanescoPortalClient` con Playwright + Chromium headless en Docker (27/27 pruebas en verde) y `/code-review` `Ready to commit` | Completado |
| 2026-12-29 | Aprobación de estrategia Dual-Track (`plan-tesoreria.md`) y adaptación de `BanescoPortalClient` a `#ctl00_cp_frmAplicacion`, login multipaso y preguntas de seguridad (`AU_ValDNA.aspx`, 34/34 pruebas en verde) | Completado |
| 2026-12-30 | Registro de **Regla de Puertos Puros** (`StatementExtractionPort` + Pydantic), aprobación de **Contrato Gate 0 (`treasury-contracts v1.0.0`)**, implementación de Historia #5 (`story-05`), `review-01/02/03/05`, **46/46 pruebas en verde**, commit y push | Completado (push) |
| 2026-12-31 | Definición de congelación `v0.1.0`, alcance UAT `v0.2.0` (correo `switch = false`, journals Banesco compartido y Mercantil dedicado), actualización de `BACKLOG.md` a 15 historias (`#14` y `#15`) y registro de hallazgos de PDFs reales | Aprobado |
| 2026-12-31 | Refinamiento y aprobación de **Historia #14** (`story-14.md`: Banesco Empresas PDF por correo con validación de continuidad de saldos) en `/story` | Aprobado |