## Historia
Como analista contable, quiero enviar un estado de cuenta de Banesco en TXT a la bandeja de correo configurada y que sus movimientos se carguen automáticamente como líneas de extracto en su diario de Odoo, para tenerlos listos para conciliar sin carga manual.

## Criterios de aceptación
- [ ] Dado que envío a la bandeja de correo configurada un mensaje nuevo con un estado de cuenta de Banesco adjunto en formato TXT, cuando la automatización procesa la bandeja, entonces todos los movimientos del archivo aparecen registrados como líneas de extracto en el diario de Banesco en Odoo v18.0 con su fecha, referencia, concepto y monto, listos para conciliar.
- [ ] Dado que el estado de cuenta TXT de Banesco contiene abonos y cargos, cuando sus movimientos quedan registrados en Odoo v18.0, entonces los abonos aparecen con monto positivo, los cargos con monto negativo y el total de líneas creadas coincide con los movimientos del archivo.
- [ ] Dado que llega a la bandeja configurada un mensaje sin adjunto TXT o con un archivo TXT que no contiene movimientos bancarios, cuando la automatización procesa la bandeja, entonces el mensaje se omite y no se crea ninguna línea de extracto en Odoo v18.0.

## Plan
- Configurar el servicio contenedorizado en segundo plano con los parámetros de conexión al buzón de correo, al proveedor de IA y a Odoo v18.0 (apuntando al diario de Banesco).
- Consultar por IMAP los mensajes nuevos en la bandeja configurada, descargar el adjunto cuando sea formato TXT y omitir los correos sin adjunto TXT.
- Transformar el contenido del estado de cuenta TXT a formato Markdown.
- Enviar el contenido en Markdown al modelo de IA configurado para extraer la lista estructurada de movimientos con fecha, referencia, concepto y monto con signo.
- Registrar los movimientos extraídos como líneas de extracto bancario en el diario de Banesco en Odoo v18.0 vía XML-RPC cuando existan movimientos válidos.

## Fuera de alcance
- Estados de cuenta en formato PDF (Historia #2).
- Switch booleano por banco y descarga automática desde el portal web de Banesco, preguntas de seguridad o 2FA (Historias #3, #4, #5 y #6).
- Recepción o descarga para Mercantil y Provincial (Historias #7 y #8).
- Selección dinámica de diario por múltiples divisas (Historia #9).
- Almacenamiento vectorizado del Markdown en PostgreSQL con pgvector y control de duplicados (Historias #10 y #11).
- Correos de confirmación de carga o alertas de error (Historias #12 y #13).

## Sugerencias (tú decides)
- Ninguna por adelantado: al no existir código previo, mantenemos el flujo lineal más simple sin introducir abstracciones anticipadas para futuros bancos o canales.