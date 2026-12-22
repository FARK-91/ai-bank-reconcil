# Plan de Pruebas e Implementación — Historia #2

## Historia de referencia

**Historia #2 (`story-02`):** Como analista contable, quiero que los estados de cuenta en formato PDF también se conviertan y carguen automáticamente en Odoo, para conciliar sin depender del formato del archivo. *(Requiere: #1)*

## Decisiones técnicas acordadas

* **Librería local de PDF:** `pdfplumber` (agregada al entorno Docker para lectura multipágina con preservación de columnas y tablas).
* **Estrategia de conversión y extracción:** Extracción página por página (`PDF → lista de páginas Markdown`), propagando el período detectado en la portada (`Período: MM-YYYY`) hacia las páginas siguientes, y envío individual a `AiClient.extract_movements(markdown)` para evitar truncamientos en extractos extensos.
* **No regresión sobre Historia #1:** Se preservan intactos el flujo TXT, las firmas públicas actuales (`ImapClient`, `txt_to_markdown`, `AiClient`, `OdooClient`, `sync_banesco_txt`) y las 8 pruebas unitarias en verde.

---

## Lista de pruebas aprobada

1. **`test_imap_client_extracts_pdf_and_txt_attachments_ignoring_other_formats`**
   * **Ubicación:** `tests/test_imap_adapter.py` (`ImapClient`).
   * **Criterio cubierto:** CA1 y CA2 — Descarga adjuntos `.pdf` (bytes) y `.txt` (texto UTF-8), ignorando otros formatos y manteniendo compatibilidad con el contrato actual de mensajes TXT.
2. **`test_pdf_to_markdown_splits_pages_propagates_period_and_preserves_columns`**
   * **Ubicación:** `tests/test_markdown.py` (`pdf_to_markdown_pages` en `src/markdown.py`).
   * **Criterio cubierto:** CA1 — Genera un bloque Markdown por página, propaga el período de la portada hacia las páginas siguientes y conserva la estructura tabular/columnas descartando ruido visual.
3. **`test_pipeline_processes_multipage_pdf_per_page_and_creates_all_odoo_statement_lines`**
   * **Ubicación:** `tests/test_sync.py` (`sync_banesco_txt` en `src/sync.py`).
   * **Criterio cubierto:** CA1 — Convierte un PDF multipágina, consulta `AiClient.extract_movements` por cada página, consolida los movimientos (fecha completa, referencia, concepto y monto con signo, excluyendo resúmenes y saldo anterior) y crea todas las líneas en `OdooClient.create_statement_lines`.
4. **`test_pipeline_processes_mixed_txt_and_pdf_messages_without_breaking_txt_flow`**
   * **Ubicación:** `tests/test_sync.py` (`sync_banesco_txt` en `src/sync.py`).
   * **Criterio cubierto:** CA2 — Procesa un lote mixto con mensajes TXT y PDF en la misma ejecución sin alterar el comportamiento previo de TXT.
5. **`test_pipeline_skips_pdf_without_movements_creating_no_odoo_lines`**
   * **Ubicación:** `tests/test_sync.py` (`sync_banesco_txt` en `src/sync.py`).
   * **Criterio cubierto:** CA3 — Si las páginas de un PDF no producen movimientos bancarios válidos, omite el archivo y no invoca a `OdooClient`.
6. **`test_pipeline_skips_corrupted_or_unreadable_pdf_and_continues_processing_batch`**
   * **Ubicación:** `tests/test_sync.py` (`sync_banesco_txt` en `src/sync.py`).
   * **Criterio cubierto:** CA3 — Ante un PDF corrupto o ilegible, omite ese mensaje sin detener el procesamiento del resto del lote ni crear líneas erróneas.

---

## Verificaciones manuales

* **VM1 — Extracto real multipágina de Banesco en Docker:** ✅ **Aprobada (2026-12-22)** — Parser local extrajo **251/251 líneas** (216 cargos por `-2.436.207,38` y 35 abonos por `+1.973.057,29`) en `< 1 s`, con fecha completa `2026-11-DD`, sin banners, sin resúmenes y sin `SALDO MES ANTERIOR`.
* **VM2 — Lote mixto real (TXT + PDF):** *(Opcional / cubierta por prueba unitaria)* Banesco solo entrega PDF real; si se desea probar manualmente en vivo, basta con adjuntar un `.txt` de prueba junto al PDF.
* **VM3 — Tolerancia a PDF inválido en vivo:** ✅ **Cerrada (2026-12-22)** — Validado en lote real (PDF Banesco extrajo `251` líneas localmente y el PDF no bancario cayó correctamente al fallback de IA; cuota `429` externa de OpenRouter en tier gratuito). PDF corrupto y PDF sin movimientos cubiertos por pruebas unitarias en verde.

---

## Plan de implementación paso a paso (ciclos TDD)

Cada paso ejecuta 1 ciclo completo (`rojo → código mínimo → verde`), limitado a ≤ ~50 líneas y ≤ 3 archivos:

1. **Paso 1 — Dependencia y Prueba #1 (`src/imap_adapter.py`, `tests/test_imap_adapter.py`, configuración Docker):**
   * Agregar `pdfplumber` a las dependencias del contenedor Docker.
   * Ampliar `ImapClient.fetch_new_messages()` para extraer adjuntos `.pdf` (bytes) junto con `.txt`, ignorando otros formatos y sin romper la aserción exacta de las pruebas existentes de TXT.
2. **Paso 2 — Prueba #2 (`src/markdown.py`, `tests/test_markdown.py`):**
   * Implementar `pdf_to_markdown_pages(pdf_bytes)` con `pdfplumber` para devolver una lista de strings Markdown (uno por página), extrayendo y propagando el período de la portada y preservando la estructura de columnas/tablas.
3. **Paso 3 — Prueba #3 (`src/sync.py`, `src/ai_adapter.py` si aplica, `tests/test_sync.py`):**
   * Integrar el procesamiento de `pdf_content` en `src/sync.py` iterando cada página Markdown contra `ai_client.extract_movements`, consolidando los movimientos y registrándolos con `odoo_client.create_statement_lines`.
4. **Paso 4 — Prueba #4 (`src/sync.py`, `tests/test_sync.py`):**
   * Validar el enrutamiento mixto TXT + PDF en un mismo lote y confirmar que las 8 pruebas de Historia #1 siguen en verde.
5. **Paso 5 — Prueba #5 (`src/sync.py`, `tests/test_sync.py`):**
   * Verificar que un PDF sin movimientos válidos consolidados no dispare llamadas a `OdooClient`.
6. **Paso 6 — Prueba #6 (`src/sync.py`, `tests/test_sync.py`):**
   * Capturar errores de lectura/decodificación de PDF corrupto o ilegible para omitir el mensaje defectuoso y continuar con el resto del lote.
7. **Paso 7 — Cierre de `/pair`:**
   * Ejecutar verificaciones manuales (VM1–VM3) en Docker.
   * Sugerir ejecución de `/code-review`, evaluar refactors en verde (separados de funcionalidad) y proponer mensajes de commit (sin ejecutar commit).