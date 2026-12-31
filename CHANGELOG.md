# Changelog

Todos los cambios relevantes del proyecto **Conciliación Bancaria Automatizada (MVP 1 — Track A)** se documentan en este archivo siguiendo [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Planificado (Alcance UAT `v0.2.0` — solo correo, `switch = false`)
- **Historia #14:** Soporte para estados de cuenta de **Banesco Empresas (PDF)** por bandeja IMAP con validación de continuidad de saldos hacia `ODOO_BANESCO_JOURNAL_ID`.
- **Historia #15:** Soporte para estados de cuenta de **Banco Mercantil (PDF)** por bandeja IMAP hacia `ODOO_MERCANTIL_JOURNAL_ID`.

## [0.1.0] - 2026-12-31

### Agregado
- **Historia #1 (TXT → Odoo v18.0):** Ingesta por bandeja IMAP, conversión a Markdown, extracción mediante proveedor de IA agnóstico y creación de líneas en `account.bank.statement.line` vía XML-RPC (`src/main.py` con soporte `--once` y ejecución continua en segundo plano dockerizada).
- **Historia #2 (PDF + Extracción Híbrida):** Lectura local multipágina con `pdfplumber`, parser determinístico local por coordenadas para Banesco Personal (`parse_banesco_pdf_movements`) con respaldo de IA ante cambios de formato y tolerancia a PDFs corruptos o sin movimientos.
- **Historia #3 (Switch y Portal Web Banesco):** Switch booleano configurable por banco (`BANESCO_USE_PORTAL`) y cliente `BanescoPortalClient` con Playwright + Chromium headless en Docker.
- **Historia #4 (Preguntas de seguridad):** Manejo de login multipaso dentro del iframe `#ctl00_cp_frmAplicacion` y respuesta automática de preguntas de seguridad predeterminadas (`BANESCO_SECURITY_QUESTIONS`) con corte inmediato sin reintentos ante pregunta desconocida o rechazo.
- **Historia #5 (Doble factor 2FA):** Verificación de doble factor mediante lectura de códigos OTP por correo electrónico (IMAP) y generación de tokens TOTP (`pyotp`).
- **Arquitectura Puertos Puros (Core Protegido):** Encapsulación de parsers locales, generación de Markdown y fallback IA dentro de `src/core_parsing/` detrás de `StatementExtractionPort` usando únicamente modelos Pydantic (`pydantic>=2.0`), sin dependencias de infraestructura (`psycopg`, `sqlalchemy`, `xmlrpc` ni `playwright`), alineado al Contrato Gate 0 (`treasury-contracts v1.0.0`).
- **Calidad y gobernanza:** Suite automatizada con 46 pruebas unitarias en verde dentro de Docker y trazabilidad completa de revisiones en `code-review/` (`review-01.md` a `review-05.md`).