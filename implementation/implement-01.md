# Plan de Implementación — Historia #1 (Banesco TXT → Odoo v18.0)

## Historia
Como analista contable, quiero enviar un estado de cuenta de Banesco en TXT a la bandeja de correo configurada y que sus movimientos se carguen automáticamente como líneas de extracto en su diario de Odoo, para tenerlos listos para conciliar sin carga manual.

## Criterios de aceptación
- [x] Dado que envío a la bandeja de correo configurada un mensaje nuevo con un estado de cuenta de Banesco adjunto en formato TXT, cuando la automatización procesa la bandeja, entonces todos los movimientos del archivo aparecen registrados como líneas de extracto en el diario de Banesco en Odoo v18.0 con su fecha, referencia, concepto y monto, listos para conciliar.
- [x] Dado que el estado de cuenta TXT de Banesco contiene abonos y cargos, cuando sus movimientos quedan registrados en Odoo v18.0, entonces los abonos aparecen con monto positivo, los cargos con monto negativo y el total de líneas creadas coincide con los movimientos del archivo.
- [x] Dado que llega a la bandeja configurada un mensaje sin adjunto TXT o con un archivo TXT que no contiene movimientos bancarios, cuando la automatización procesa la bandeja, entonces el mensaje se omite y no se crea ninguna línea de extracto en Odoo v18.0.

## Plan de trabajo
1. Configurar el servicio contenedorizado en segundo plano con los parámetros de conexión al buzón de correo, al proveedor de IA y a Odoo v18.0 (apuntando al diario de Banesco).
2. Consultar por IMAP los mensajes nuevos en la bandeja configurada, descargar el adjunto cuando sea formato TXT y omitir los correos sin adjunto TXT.
3. Transformar el contenido del estado de cuenta TXT a formato Markdown.
4. Enviar el contenido en Markdown al modelo de IA configurado para extraer la lista estructurada de movimientos con fecha, referencia, concepto y monto con signo.
5. Registrar los movimientos extraídos como líneas de extracto bancario en el diario de Banesco en Odoo v18.0 vía XML-RPC cuando existan movimientos válidos.

## Lista de pruebas aprobada (TDD — `/pair`)

| # | Prueba | Dónde se prueba | Cobertura |
|---|---|---|---|
| 1 | `test_carga_movimientos_de_txt_banesco_en_diario_odoo` | Servicio principal de sincronización (dobles en bordes IMAP, IA y Odoo) | Criterio 1: fecha, referencia, concepto y monto en el diario de Banesco |
| 2 | `test_registra_abonos_positivos_cargos_negativos_y_total_exacto` | Servicio principal de sincronización | Criterio 2: abonos `+`, cargos `-`, cantidad exacta de líneas |
| 3 | `test_omite_correo_sin_adjunto_txt_sin_crear_lineas_en_odoo` | Servicio principal de sincronización | Criterio 3: correo sin adjunto `.txt` |
| 4 | `test_omite_txt_sin_movimientos_bancarios_sin_crear_lineas_en_odoo` | Servicio principal de sincronización | Criterio 3: `.txt` sin movimientos bancarios |
| 5 | `test_convierte_txt_a_markdown` | Conversor TXT → Markdown | Plan: transformación de TXT a `.md` |
| 6 | `test_adaptador_imap_descarga_adjunto_txt_de_correos_nuevos` | Adaptador IMAP | Plan: lectura de mensajes nuevos y descarga de `.txt` |
| 7 | `test_adaptador_ia_extrae_movimientos_desde_markdown` | Adaptador de IA | Plan: extracción estructurada desde Markdown |
| 8 | `test_adaptador_odoo_crea_lineas_de_extracto_por_xmlrpc` | Adaptador XML-RPC de Odoo | Plan: creación de líneas en diario de Banesco en Odoo v18.0 |

### Verificación manual (al cerrar la lista en verde)
- Levantar el servicio contenedorizado con credenciales reales (IMAP, API de IA y Odoo v18.0).
- Enviar un correo de prueba con un estado de cuenta TXT de Banesco a la bandeja configurada.
- Confirmar en Odoo v18.0 que las líneas aparecen en el diario de Banesco con fecha, referencia, concepto y monto (signos correctos), listas para conciliar.

## Fuera de alcance
- Estados de cuenta en formato PDF (Historia #2).
- Switch booleano por banco y descarga automática desde el portal web de Banesco, preguntas de seguridad o 2FA (Historias #3, #4, #5 y #6).
- Recepción o descarga para Mercantil y Provincial (Historias #7 y #8).
- Selección dinámica de diario por múltiples divisas (Historia #9).
- Almacenamiento vectorizado del Markdown en PostgreSQL con pgvector y control de duplicados (Historias #10 y #11).
- Correos de confirmación de carga o alertas de error (Historias #12 y #13).

## Dinámica de ejecución (`/pair`)
- Ciclos TDD estrictos: 1 test → rojo → código mínimo → verde → pausa para revisión.
- Máximo ~50 líneas o 3 archivos por paso.
- Sin commits automáticos (solo mensajes sugeridos cuando corresponda).
