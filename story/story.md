## Historia
Como analista contable, quiero que al llegar un correo de Banesco con un estado de cuenta en TXT sus movimientos se carguen automáticamente como líneas de extracto en el diario correspondiente de Odoo, para tenerlos listos para conciliar sin carga manual.

## Criterios de aceptación
- [ ] Dado que llega un correo nuevo de Banesco con un estado de cuenta adjunto en formato TXT, cuando el servicio revisa la bandeja configurada, entonces todos los movimientos del archivo aparecen creados como líneas de extracto en el diario de Banesco en Odoo v18.0 con su fecha, referencia, concepto y monto, listos para conciliar.
- [ ] Dado que el estado de cuenta TXT de Banesco contiene ingresos y egresos, cuando se registran en Odoo v18.0, entonces los créditos se reflejan con monto positivo, los débitos con monto negativo y la cantidad de líneas creadas coincide exactamente con los movimientos del archivo.
- [ ] Dado que llega un correo de otro remitente o un correo de Banesco sin archivo adjunto TXT, cuando el servicio revisa la bandeja, entonces el correo se ignora y no se crea ninguna línea en Odoo.

## Plan
- Preparar la configuración mínima del servicio dockerizado con credenciales y parámetros de conexión para correo entrante, API de IA y Odoo v18.0 (incluyendo el remitente de Banesco y el diario destino).
- Conectar por IMAP a la bandeja de entrada para detectar correos nuevos de Banesco y descargar el adjunto TXT.
- Convertir el contenido del TXT descargado a formato Markdown.
- Enviar el Markdown al modelo de IA configurado para extraer la lista estructurada de movimientos (fecha, referencia, concepto, monto y saldo).
- Conectar con Odoo v18.0 vía XML-RPC y crear las líneas de extracto bancario en el diario configurado para Banesco.

## Fuera de alcance
- Procesamiento de estados de cuenta en formato PDF (Historia #2).
- Bancos Mercantil y Provincial (Historias #3 y #4).
- Selección dinámica de diario o conversión para múltiples monedas (Historia #5).
- Persistencia del Markdown y embeddings en PostgreSQL con pgvector (Historia #6).
- Detección y bloqueo de estados de cuenta duplicados ya procesados (Historia #7).
- Envío de correos de confirmación o alertas de fallo (Historias #8 y #9).

## Sugerencias (tú decides)
- Ninguna por ahora: al no existir aún código base, conviene mantener el flujo directo sin introducir abstracciones anticipadas.