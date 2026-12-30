# MEMORY — Conciliación Bancaria Automatizada

Registro histórico de decisiones y estado del trabajo.

## Estado actual

🟢 Fase: Historia #5 implementada y pusheada (46/46 pruebas unitarias en verde), `StatementExtractionPort` (`src/core_parsing/`) encapsulado con Pydantic, Gate 0 `treasury-contracts v1.0.0` aprobado y `review-01` aplicado — Pendiente: validación manual VM1/VM2 en portal real (Historia #4/#5) y avanzar a Historia #6 (`/story`)

## Registro de decisiones

### 2026-12-30 — Registro de revisiones en `code-review/`

**Contexto:** Mantener trazabilidad de los resultados de `/code-review` alineada con `story/` e `implementation/`.

**Decisión:**
- Guardar cada revisión de `/code-review` en el directorio `code-review/` como `review-XX.md`, correspondiente a `implementation/implement-XX.md` y `story/story-XX.md`.
- Se crearon `code-review/review-01.md`, `review-02.md`, `review-03.md` y `review-05.md` con las revisiones realizadas.
- Regla registrada en `AGENTS.md`.

### 2026-12-30 — Regla de arquitectura obligatoria: Puertos Puros (Preparación Core Protegido)

**Contexto:** Se levanta la pausa de Track A y Track B. Ambos MVPs se desplegarán en servidores propios con Docker sin cambiar alcance, cronograma ni backlog. Tras culminar ambos MVPs, la lógica *core* migrará a una arquitectura protegida (**Stateless Core API + Edge Ligero**, documentada en `plan-tesoreria-protegido.md`).

**Decisión (aplicación Track A — MVP 1 Ingesta):**
- Toda lógica de alto valor (*core*) debe vivir detrás de puertos puros en Python que reciban y devuelvan **únicamente modelos Pydantic**.
- Continuar sin interrupción con el cierre de la Historia #4 (BanescOnline).
- Una vez cerrada la Historia #4, encapsular los parsers locales (`parse_banesco_pdf_movements`), la generación de Markdown y el fallback de IA detrás del puerto puro `StatementExtractionPort`.
- **Criterio para `/code-review`:** ningún archivo en `core_parsing`, `core_reconciliation` o `core_agent` puede importar `psycopg`, `sqlalchemy`, `xmlrpc` ni `playwright`.
### 2026-12-30 — Gobernanza Gate 0 y repositorio `treasury-contracts` (`validacion-track-a.md`)

**Contexto:** Project Management formalizó la coordinación operativa con Track B (MVP 2) mediante `validacion-track-a.md`, definiendo cómo congelar el contrato compartido sin frenar la Historia #4 ni el backlog actual de 13 historias.

**Decisiones clave para futuras historias (#9, #10 y #11):**
- **Repositorio compartido ultraliviano `treasury-contracts`:** paquete Python mínimo (solo **Pydantic**, sin lógica de negocio ni dependencias pesadas) instalado por tag de Git (`v1.0.0`) que contendrá `CONTRACT-GATE0.md`, `sql/ingestion_v1.sql`, `models.py` (`BankMovementContract`, `StatementDocContract`) y `hashing.py` (`compute_dedup_hash()`).
- **Flujo Contract-First (sin bloquear Track A):** Track B redactará el PR inicial dentro de su Historia #1; Track A realizará revisión técnica obligatoria (30–45 min) y PM congelará `v1.0.0`. Track A adoptará el paquete recién al iniciar las Historias `#9`, `#10` y `#11`.
- **Propiedad estricta en PostgreSQL (`pgvector`):**
  - Esquema **`ingestion`** (propiedad de Track A, rol `svc_ingestion`, migraciones `alembic_version_ingestion`): tablas `bank_movements`, `statement_documents` (`.md` + embeddings), `bank_accounts` y `sync_runs`. Track B solo tendrá `SELECT`.
  - Esquema **`reconciliation`**: privado de Track B.
- **5 puntos críticos que Track A debe validar en el PR de `treasury-contracts`:**
  1. Tipo y captura de `erp_statement_line_id` (ID retornado por `account.bank.statement.line` vía XML-RPC).
  2. Formato de `bank_account_number` y `currency` (Historia #9).
  3. Estructura del `.md` completo y dimensión de embeddings en `pgvector` (Historia #10).
  4. Regla determinística de `compute_dedup_hash()` en `hashing.py` (Historia #11), contemplando referencias repetidas el mismo día (pagos móviles/comisiones o `00000000000`).
  5. Precisión decimal (`NUMERIC(18,2)`) y convención de signos (cargos negativos / abonos positivos).
- **Aislamiento en Odoo Staging:** Track A deberá confirmar su diario bancario exclusivo para pruebas de ingesta, separado del diario de conciliación de Track B.

### 2026-12-29 — Arranque en paralelo del Track B (MVP 2: Webapp + Agente IA de Conciliación) y alineación con Track A (MVP 1)

**Contexto:** Se inicia en paralelo un segundo frente con equipo dedicado (**Track B / MVP 2**) para construir una Webapp con Agente de IA conectado por API Token que permitirá al área de tesorería visualizar movimientos bancarios, facturas/documentos fiscales y pagos registrados, recibir la alternativa más probable de conciliación y ejecutar la conciliación definitiva directamente en el ERP (iniciando con Odoo v18.0 bajo una arquitectura agnóstica y parametrizable para futuros ERPs). Ver especificación completa en `plan-tesoreria.md`.

**Impacto sobre el equipo de MVP 1 (Track A):**
- **Alcance sin cambios y cero bloqueos:** El backlog actual de 13 historias del MVP 1 (cierre de Historia #4, portales de Banesco/Mercantil/Provincial, 2FA, e Historias #9, #10 y #11) **se mantiene intacto y continúa sin interrupciones ni bloqueos**. Track B trabajará desacoplado usando *seeds* de prueba y diarios separados en Odoo Staging hasta los puntos de integración acordados.
- **Puntos de convergencia (Contract-First — Gate 0):** Para integrar ambos frentes sin retrabajo cuando Track A cierre las Historias `#9`, `#10` y `#11`, ambos equipos acordarán un contrato mínimo en PostgreSQL (esquemas separados `ingestion.*` vs. `reconciliation.*`) que contemple:
  1. Persistencia del ID nativo devuelto por Odoo al crear cada línea (`erp_statement_line_id` de `account.bank.statement.line`), indispensable para que Track B ejecute la conciliación definitiva sobre la línea exacta.
  2. Campos de identificación de cuenta y divisa (`bank_account_number`, `currency`) alineados con la Historia #9.
  3. Persistencia intacta del `.md` completo y embeddings en `pgvector` (Historia #10) y del hash de deduplicación compuesto (Historia #11).
  4. Uso de diarios bancarios separados en Odoo Staging para evitar colisiones entre pruebas de ingesta (Track A) y pruebas de conciliación transaccional (Track B).
- **Invitación a propuestas de mejora desde Track A:** Se invita al equipo del MVP 1 a proponer mejoras técnicas o ajustes oportunos sobre su implementación actual (por ejemplo, exponer funciones del pipeline para invocación asíncrona/cola además de `--once`, enriquecer metadatos al persistir `.md` en `pgvector` o capturar el `erp_statement_line_id` en `OdooClient`) siempre que agreguen valor y faciliten la convergencia con el MVP 2 sin comprometer las entregas actuales.

### 2026-12-29 — Hallazgos reales del login de BanescOnline Personal (Historia #4, VM2 parcial)

**Contexto:** Inspección segura (sin envío de credenciales) del portal real `https://www.banesconline.com/mantis/Website/Login.aspx` desde navegador y Chromium headless en Docker.

**Hallazgos confirmados:**
- **Sin bloqueo anti-bot en pantalla de login:** Chromium headless cargó el portal correctamente.
- **Iframe obligatorio:** todo el flujo de autenticación vive dentro de `<iframe id="ctl00_cp_frmAplicacion">`.
- **Login multipaso (no es pantalla única):**
  1. **Paso 1 (`CAU/inicio/LoginDNA.aspx?svc=mantis`):** campo `#txtUsuario` (`type="text"`) + botón `#bAceptar` (`type="submit"`).
  2. **Paso 2 (`CAU/inicio/ContrasenaDNA.aspx?svc=mantis`):** campo `#txtClave` (`type="password"`, con `onpaste="return false"`) + botón `#bAceptar` (`type="submit"`).
  3. **Paso 3 (pendiente):** pantalla de preguntas de seguridad y posteriormente menú de *Estados de Cuenta* / descarga del último PDF mensual.

**Próximos pasos para la siguiente sesión:**
1. Obtener el HTML interno (dentro del iframe) de la pantalla de **preguntas de seguridad** y del menú/botón de descarga de *Estados de Cuenta*.
2. Actualizar `BanescoPortalClient` (`src/banesco_portal.py`) con TDD (`/pair`) para operar dentro de `page.frame_locator("#ctl00_cp_frmAplicacion")` y ejecutar el login en pasos (`#txtUsuario` → `#bAceptar` → `#txtClave` → `#bAceptar` → preguntas de seguridad).
3. Ejecutar **VM1** real en Docker (o con mock local previo si aplica) y verificar descarga de PDF y carga en Odoo v18.0.
4. Ejecutar `/code-review story-04` en contexto limpio, cerrar `story-04` y hacer commit.

### 2026-12-22 — Estrategia híbrida de extracción: parser local primero + fallback IA (todos los bancos)

**Contexto:** En la verificación real de VM1 (PDF de 3 páginas de Banesco, 251 movimientos), enviar el extracto directamente a modelos gratuitos de IA resultó lento, propenso a `HTTP 429` y con pérdida silenciosa de filas (208/251). El parser determinístico local por coordenadas (`parse_banesco_pdf_movements`) extrajo 251/251 movimientos en `0.409 s` con exactitud al céntimo (`216` cargos por `-2.436.207,38` y `35` abonos por `+1.973.057,29`).

**Decisión:**
- Aplicar la misma dinámica para todos los bancos que se agreguen (Banesco, Mercantil, Provincial y futuros):
  1. **Parser local determinístico primero:** procesar cada formato conocido localmente en Python (`pdfplumber` / parsing nativo) para máxima velocidad, cero errores `429` y 100% de exactitud.
  2. **IA como fallback ante cambios de formato:** si un banco cambia su plantilla sin avisar o llega un formato no reconocido (el parser local devuelve `[]` o falla), la IA interviene como respaldo para procesar el extracto y servir de insumo para adaptar/actualizar el parser local al nuevo formato.
  3. **Histórico en Markdown intacto:** al implementar las Historias #10 y #11 (`pgvector`), el `.md` completo debe generarse y persistirse igualmente aunque la extracción hacia Odoo se haya resuelto con el parser local.

### 2026-12-21 — Formato real de Banesco (PDF) y hallazgos del extracto de muestra

**Contexto:** Con la Historia #1 ya implementada sobre flujo TXT, se confirma que Banesco entrega su estado de cuenta financiero real en formato PDF y no en TXT. Se revisó un extracto real de muestra (3 páginas, 251 movimientos) para evaluar impacto sobre el análisis previo.

**Decisión:**
- Conservar intacta la Historia #1 (flujo TXT) como cobertura reutilizable para otros bancos que exporten en texto plano, sin modificar el backlog ni el stack vigente.
- Abordar la extracción de estados de cuenta PDF de Banesco directamente en la Historia #2 (`Requiere: #1`).
- Registrar hallazgos técnicos del PDF real para su consideración en historias posteriores:
  - **Historia #2 (PDF → Markdown → IA):** Diseño multipágina con banners publicitarios, tablas de resumen no transaccionales (`RESUMEN DE MOVIMIENTOS`, `RESUMEN DE SALDOS`, fila `SALDO MES ANTERIOR`) y tabla de movimientos en doble columna por página con encabezados repetidos; fechas divididas (`Período: MM-YYYY` en portada y solo `DIA` por fila); montos locales (`.` miles, `,` decimales) en columnas separadas (`CARGOS`/`ABONOS`); y alto volumen por archivo (~250+ movimientos), lo que exige cuidado en la extracción estructural de columnas y control frente a truncamientos en la respuesta de IA usando los totales de control del resumen.
  - **Historia #9 (Multi-moneda / asignación de diarios):** El documento incluye el encabezado `No. de Cuenta`, útil como referencia para mapear cuenta y diario en Odoo.
  - **Historia #11 (Control de duplicados):** Existen referencias repetidas en movimientos distintos del mismo día (p. ej., pagos móviles y su comisión, o cargos con referencia `00000000000`), por lo que la deduplicación no deberá depender únicamente de la referencia.

### 2026-12-21 — Decisiones técnicas de la Historia #1 (Banesco TXT → Odoo v18.0)

**Contexto:** Implementación del walking skeleton (Historia #1) bajo `/pair` sin código previo.

**Decisión:**
- Usar únicamente la librería estándar de Python 3.12 (0 dependencias externas en Historia #1: `imaplib`, `email.policy`, `json`, `urllib.request`, `xmlrpc.client`) y `unittest` para la suite unitaria.
- Alinear el contrato de movimientos extraídos directamente a los campos nativos de `account.bank.statement.line` en Odoo v18.0 (`date`, `ref`, `payment_ref`, `amount`).
- Diseñar adaptadores con inyección de dependencias (`ImapClient`, `AiClient`, `OdooClient`) y un punto de entrada `src/main.py` con soporte `--once` para verificación manual en Docker.
- Crear la skill `/code-review` en `.agents/skills/code-review/SKILL.md` para revisiones en contexto limpio antes de commitear.

### 2026-12-18 — Cambio de alcance: Doble vía de obtención (Portal Web + Correo) y soporte 2FA

**Contexto:** Banesco no envía estados de cuenta automáticamente por correo electrónico. Se requiere que todos los bancos del MVP (Banesco, Mercantil y Provincial) soporten dos vías de ingreso controladas por un switch booleano por banco, contemplando las validaciones de seguridad de los portales bancarios.

**Opciones evaluadas:**
- Switch global único vs. switch independiente por banco.
- Credenciales estáticas únicamente vs. soporte completo en MVP para preguntas predeterminadas y 2FA (correo, token, SMS).

**Decisión:**
- Implementar un switch booleano por banco (con valor por defecto configurable):
  - `true` (Alternativa 1): ejecución periódica programada donde el agente ingresa al portal web del banco y descarga el estado de cuenta.
  - `false` (Alternativa 2): un humano envía el estado de cuenta a la bandeja de correo configurada y la llegada del correo dispara la automatización.
- Cubrir en el MVP los desafíos de autenticación en portales: preguntas de seguridad predeterminadas y 2FA mediante lectura IMAP (correo), `pyotp` (token TOTP) y webhook ligero / reenvío a bandeja (SMS).
- Ampliar el stack dockerizado incorporando Playwright (Python headless), `pyotp` y un receptor ligero para códigos SMS/externos.
- Reestructurar el backlog de 9 a 13 historias verticales, iniciando el walking skeleton (Historia #1) con el flujo por bandeja de correo enviado por un humano para Banesco en TXT (`switch = false`).

### 2026-12-15 — Alcance inicial del MVP y decisiones estructurales

**Contexto:** Automatización en segundo plano para conciliar saldos bancarios de Banesco, Mercantil y Provincial hacia Odoo v18.0.

**Decisión:**
- Operación en segundo plano sin interfaz web propia; notificaciones por correo ante éxito o error.
- Conversión de estados de cuenta (TXT/PDF) a `.md`, extracción de movimientos por IA y carga como líneas de extracto bancario en Odoo v18.0 vía XML-RPC.
- Persistencia de los `.md` vectorizados en PostgreSQL (`pgvector`) para histórico auditable y control de duplicados en este MVP (chat con IA reservado para el siguiente MVP).
- Decisiones costosas aplicables: Multi-moneda únicamente.

### 2026-12-15 — Definición del stack tecnológico (actualizado el 2026-12-18)

**Stack vigente:**

| Capa | Tecnología |
|---|---|
| Lenguaje | Python 3.12+ |
| Automatización Web (Portales) | Playwright (headless) |
| Autenticación 2FA / Seguridad | IMAP (OTP correo), `pyotp` (TOTP), webhook ligero / reenvío correo (SMS) |
| Correo (entrada / notificaciones) | IMAP / SMTP estándar |
| Base de datos vectorial | PostgreSQL + `pgvector` |
| Extracción y procesamiento IA | Extracción local TXT/PDF + API de IA agnóstica por configuración |
| Integración ERP | `xmlrpc.client` (Odoo v18.0) |
| Contenerización | Docker (worker con Playwright + PostgreSQL) |

## Historial de trabajo

| Fecha | Acción | Estado |
|---|---|---|
| 2026-12-15 | Definición inicial de contexto, stack y primer backlog (9 historias) | Reemplazado por cambio de alcance |
| 2026-12-18 | Pausa en `/pair` antes de escribir código por cambio de alcance (portales web + switch + 2FA) | Completado |
| 2026-12-18 | Aprobación del nuevo backlog (13 historias) y actualización de `AGENTS.md`, `MEMORY.md` y `BACKLOG.md` | Aprobado |
| 2026-12-21 | Implementación TDD (`/pair`) de Historia #1 (Banesco TXT → Markdown → IA → Odoo v18.0), refactor de integración Markdown, skill `/code-review` (`Ready to commit`) y entorno Docker | Completado |
| 2026-12-21 | Registro de aclaración de formato real de Banesco (PDF), preservación de flujo TXT y hallazgos técnicos para Historias #2, #9 y #11 | Registrado |
| 2026-12-21 | Historia #2 — Paso 1: `pdfplumber` en `requirements.txt` y extracción de adjuntos `.pdf`/`.txt` en `src/imap_adapter.py` | Completado |
| 2026-12-21 | Historia #2 — Paso 2: `pdf_to_markdown_pages` multipágina con propagación de período y preservación de columnas en `src/markdown.py` | Completado |
| 2026-12-21 | Historia #2 — Pasos 3–6: Integración de PDF multipágina por página y tolerancia a PDFs corruptos/sin movimientos en `src/sync.py` (14/14 en verde en Docker) | Completado |
| 2026-12-21 | Refactor en tests: extracción de `FakePdfPage` y `FakePdfDocument` a `tests/pdf_fakes.py` | Completado |
| 2026-12-21 | Fix blocker de `/code-review`: actualización de `EXTRACTION_PROMPT` en `src/ai_adapter.py` (fecha completa desde `Período: MM-YYYY`, montos locales, exclusión de ruido/resúmenes/`SALDO MES ANTERIOR`, respuesta `[]`) con prueba unitaria (15/15 en verde en Docker) | Completado |
| 2026-12-22 | Historia #2 cerrada: optimizaciones de rendimiento (Markdown sin duplicación, `temperature=0` + JSON compacto, paralelismo `ThreadPoolExecutor`, chunking 40 filas, validación estricta JSON), `parse_banesco_pdf_movements` local por coordenadas con fallback a IA (22/22 pruebas en verde), verificación real VM1 (`251/251` en `0.409 s`) y trazas en tiempo real | Completado |
| 2026-12-23 | Historia #3 cerrada: switch `BANESCO_USE_PORTAL`, `BanescoPortalClient` con Playwright + Chromium headless en Docker (`libatomic1`), manejo seguro de fallos del portal sin detener el ciclo (27/27 pruebas en verde), VM1 y VM3 aprobadas en Docker (VM2 diferida a Historia #4) y `/code-review` `Ready to commit` | Completado |
| 2026-12-24 | Historia #4 (`/pair`): `implementation/implement-04.md`, `parse_security_questions` (`BANESCO_SECURITY_QUESTIONS` en `src/main.py` y `.env.example`), normalización y respuesta de preguntas de seguridad con corte inmediato sin reintentos ante pregunta desconocida o rechazo en `src/banesco_portal.py` (33/33 pruebas en verde en Docker; pendiente VM1/VM2, `/code-review` y commit) | En revisión |
| 2026-12-29 | Historia #4 (VM2 parcial): confirmados iframe `#ctl00_cp_frmAplicacion` y login real en pasos de BanescOnline Personal (`LoginDNA.aspx`: `#txtUsuario` + `#bAceptar` → `ContrasenaDNA.aspx`: `#txtClave` + `#bAceptar`); Chromium headless carga el portal sin bloqueo. Pendiente HTML de preguntas de seguridad, adaptación de `BanescoPortalClient`, VM1/VM2, `/code-review` y commit | En progreso |
| 2026-12-30 | Registro de **Regla de Puertos Puros** (`StatementExtractionPort` + modelos Pydantic tras cerrar Historia #4) en `AGENTS.md` y `MEMORY.md` | Registrado |
| 2026-12-30 | Revisión y aprobación de **Contrato Gate 0 (`treasury-contracts` tag `v1.0.0`)** de Track B (signos, `vector(1536)`, `occurrence_index` en `compute_dedup_hash()`, normalización de `currency`; 5/5 pruebas unitarias en verde). Pendiente cerrar Historia #4 y luego encapsular `StatementExtractionPort` | Aprobado |
| 2026-12-30 | Historia #4 (hallazgo real): confirmados selectores de preguntas (`#lblPrimeraP/#lblSegundaP`, `#txtPrimeraR/#txtSegundaR`, `#bAceptar`) y descarga (`#m_11` → `Consultar.aspx` → `#ctl00_cp_wz_ddlmes` → `#ctl00_cp_wz_btnNext`), logging de preguntas no configuradas y fix de `FrameLocator` (33/33 pruebas en verde). Orden real confirmado: `#txtUsuario` → `#bAceptar` → **preguntas de seguridad** → `#txtClave` → `#bAceptar`. VM1 en espera | En pausa |
| 2026-12-29 | Aprobación de estrategia Dual-Track (`plan-tesoreria.md`): arranque en paralelo de Track B (MVP 2 — Webapp + Agente IA + Conciliación Transaccional) con equipo independiente; alcance de Track A (MVP 1) sin cambios y definición de puntos de convergencia Gate 0 | Registrado |
| 2026-12-29 | Historia #4 (`/pair`): adaptación de `BanescoPortalClient` a `frame_locator("#ctl00_cp_frmAplicacion")`, login multipaso (`#txtUsuario` → `#bAceptar` → `#txtClave` → `#bAceptar`) y selectores reales de `AU_ValDNA.aspx` (`#lblPrimeraP, #lblSegundaP`, `#txtPrimeraR, #txtSegundaR`, `#bAceptar`); 34/34 pruebas en verde en Docker | En progreso |
| 2026-12-30 | Historia #5 (`story-05`) implementada (`/pair`), `StatementExtractionPort` en `src/core_parsing/` (`pydantic>=2.0`, `pyotp`), `review-01` aplicado, conflictos de merge resueltos, **46/46 pruebas en verde**, commit y push realizados al repo | Completado (push) |
| 2026-12-30 | Diagnóstico seguro en `BanescoPortalClient`: logs de frames y conteo de preguntas, corte inmediato sin reintentos si algún frame redirige a `Error.aspx` (detectado `CAU/Comunes/Error.aspx?P=1` tras `#txtUsuario` → `#bAceptar`, probable huella `HeadlessChrome` o sesión previa). Pendiente probar `user_agent` estándar en un único intento controlado y avanzar a Historia #6 | En progreso |
