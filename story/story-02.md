# Historia #2

## Historia

Como analista contable, quiero que los estados de cuenta en formato PDF también se conviertan y carguen automáticamente en Odoo, para conciliar sin depender del formato del archivo. *(Requiere: #1)*

## Estado

Cerrada (2026-12-22) — 22/22 pruebas unitarias en verde; parser local de Banesco verificado en Docker sobre PDF real multipágina (`251/251` movimientos en `0.409 s`, exacto al céntimo: `216` cargos por `-2.436.207,38` y `35` abonos por `+1.973.057,29`), con fallback automático a IA para formatos no reconocidos.

## Criterios de aceptación

- [x] Dado que envío a la bandeja de correo configurada un mensaje nuevo con un estado de cuenta bancario en formato PDF (incluyendo extractos multipágina como el de Banesco), cuando la automatización procesa la bandeja, entonces todos los movimientos del archivo aparecen registrados como líneas de extracto en el diario configurado de Odoo v18.0 con su fecha completa, referencia, concepto y monto con signo (abonos positivos y cargos negativos), excluyendo encabezados, banners, tablas de resumen y saldo anterior.
- [x] Dado que llegan a la bandeja de correo mensajes con estados de cuenta en formato TXT y otros en formato PDF, cuando la automatización procesa la bandeja, entonces ambos formatos se procesan correctamente y sus movimientos quedan cargados en Odoo v18.0 manteniendo intacto el comportamiento previo para TXT.
- [x] Dado que llega a la bandeja configurada un mensaje con un archivo PDF sin movimientos bancarios o ilegible, cuando la automatización procesa la bandeja, entonces el archivo se omite sin detener el procesamiento y no se crea ninguna línea de extracto en Odoo v18.0.

## Plan

- Incorporar en el entorno contenedorizado la capacidad mínima de extracción local para archivos PDF multipágina, respetando la estructura de tablas y columnas por página.
- Ampliar la lectura de adjuntos en la bandeja de correo para aceptar tanto archivos TXT como PDF, omitiendo adjuntos ilegibles o de otros formatos.
- Convertir cada página del PDF a formato Markdown de forma individual, propagando el período detectado en la portada hacia las páginas siguientes y descartando ruido visual, sin alterar el flujo vigente para TXT.
- Enviar el Markdown de cada página al proveedor de IA configurado para extraer sus movimientos estructurados (fecha completa, referencia, concepto y monto con signo), evitando truncamientos en extractos extensos y filtrando resúmenes o saldos previos.
- Consolidar los movimientos válidos extraídos de todas las páginas y reutilizar la carga existente en Odoo v18.0 para crear las líneas de extracto bancario en el diario configurado.

## Fuera de alcance

- PDFs protegidos con contraseña o estados de cuenta escaneados como imagen (OCR).
- Switch booleano por banco y descarga automática desde el portal web, preguntas de seguridad o 2FA (Historias #3, #4, #5 y #6).
- Recepción o descarga específica para Mercantil y Provincial (Historias #7 y #8).
- Detección automática de cuenta/divisa y asignación dinámica de diarios en Odoo (Historia #9).
- Almacenamiento vectorizado del Markdown en PostgreSQL con `pgvector` y control de duplicados (Historias #10 y #11).
- Correos de confirmación de carga o alertas de error (Historias #12 y #13).