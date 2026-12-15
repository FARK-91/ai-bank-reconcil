# Plan de Implementación — Historia #1 (Banesco TXT → Odoo v18.0)

## Historia
Como analista contable, quiero que al llegar un correo de Banesco con un estado de cuenta en TXT sus movimientos se carguen automáticamente como líneas de extracto en el diario correspondiente de Odoo, para tenerlos listos para conciliar sin carga manual.

## Criterios de aceptación
- [ ] Dado que llega un correo nuevo de Banesco con un estado de cuenta adjunto en formato TXT, cuando el servicio revisa la bandeja configurada, entonces todos los movimientos del archivo aparecen creados como líneas de extracto en el diario de Banesco en Odoo v18.0 con su fecha, referencia, concepto y monto, listos para conciliar.
- [ ] Dado que el estado de cuenta TXT de Banesco contiene ingresos y egresos, cuando se registran en Odoo v18.0, entonces los créditos se reflejan con monto positivo, los débitos con monto negativo y la cantidad de líneas creadas coincide exactamente con los movimientos del archivo.
- [ ] Dado que llega un correo de otro remitente o un correo de Banesco sin archivo adjunto TXT, cuando el servicio revisa la bandeja, entonces el correo se ignora y no se crea ninguna línea en Odoo.

## Plan de trabajo
1. **Configuración base dockerizada:** preparar el entorno mínimo en Python 3.12+ dentro de Docker con variables de entorno para conexión IMAP, API de IA y Odoo v18.0 (incluyendo remitente esperado de Banesco y diario destino).
2. **Lectura de correo (IMAP):** conectar a la bandeja de entrada para detectar correos nuevos de Banesco y descargar el adjunto `.txt`.
3. **Conversión a Markdown:** transformar el contenido del archivo TXT descargado a formato `.md`.
4. **Extracción con IA:** enviar el contenido `.md` al proveedor de IA configurado para obtener la lista estructurada de movimientos (`fecha`, `referencia`, `concepto`, `monto`, `saldo`).
5. **Carga en Odoo v18.0 (XML-RPC):** conectar por `xmlrpc.client` y crear las líneas de extracto bancario en el diario configurado para Banesco.

## Plan de pruebas aprobado (TDD — `/pair`)

| # | Prueba | Nivel / Componente | Cobertura |
|---|---|---|---|
| 1 | `test_carga_movimientos_de_correo_banesco_txt_en_diario_odoo` | Servicio principal de sincronización (dobles en bordes IMAP, IA y Odoo) | Criterio 1 |
| 2 | `test_registra_creditos_positivos_debitos_negativos_y_conteo_exacto` | Servicio principal de sincronización | Criterio 2 |
| 3 | `test_ignora_correo_de_otro_remitente_sin_crear_lineas_en_odoo` | Servicio principal de sincronización | Criterio 3 |
| 4 | `test_ignora_correo_de_banesco_sin_adjunto_txt_sin_crear_lineas` | Servicio principal de sincronización | Criterio 3 |
| 5 | `test_adaptador_imap_descarga_adjunto_txt_de_correos_nuevos` | Adaptador IMAP | Plan (lectura IMAP) |
| 6 | `test_adaptador_ia_extrae_movimientos_desde_markdown` | Adaptador de IA | Plan (extracción IA) |
| 7 | `test_adaptador_odoo_crea_lineas_de_extracto_por_xmlrpc` | Adaptador XML-RPC de Odoo | Plan (carga en Odoo v18.0) |

### Verificación manual (al cerrar la lista en verde)
- Levantar el servicio en Docker con credenciales reales (bandeja IMAP, API de IA y Odoo v18.0).
- Enviar un correo de prueba de Banesco con un archivo `.txt` adjunto.
- Confirmar en la interfaz de Odoo v18.0 que las líneas aparecen en el diario de Banesco con signos correctos y listas para conciliar.

## Fuera de alcance en esta historia
- Estados de cuenta en formato PDF (Historia #2).
- Bancos Mercantil y Provincial (Historias #3 y #4).
- Selección dinámica de diario o conversión para múltiples monedas (Historia #5).
- Persistencia del Markdown y embeddings en PostgreSQL con `pgvector` (Historia #6).
- Detección y bloqueo de estados de cuenta duplicados (Historia #7).
- Correos de confirmación o alertas de fallo (Historias #8 y #9).

## Dinámica de ejecución (`/pair`)
- Ciclos TDD estrictos: 1 test → rojo → código mínimo → verde → pausa para revisión.
- Máximo ~50 líneas o 3 archivos por paso.
- Sin commits automáticos (solo mensajes sugeridos cuando corresponda).