# Historia #4

## Historia

Como analista contable, quiero que el ingreso automático al portal bancario responda las preguntas de seguridad predeterminadas configuradas, para completar la descarga en bancos que exigen esta validación. *(Requiere: #3)*

## Criterios de aceptación

- [ ] Dado que el switch de descarga en portal para Banesco está activado y las preguntas y respuestas de seguridad predeterminadas están configuradas, cuando BanescOnline Personal solicita responder una o más preguntas de seguridad durante el ingreso, entonces la automatización ingresa las respuestas correspondientes, completa la descarga del último estado de cuenta mensual disponible y registra sus movimientos como líneas de extracto en el diario de Banesco en Odoo v18.0.
- [ ] Dado que el ingreso automático a BanescOnline Personal no solicita preguntas de seguridad en ese ciclo, cuando se ejecuta la descarga programada, entonces el flujo continúa normalmente y carga los movimientos del estado de cuenta en Odoo v18.0 sin requerir pasos adicionales.
- [ ] Dado que BanescOnline Personal presenta una pregunta de seguridad que no está configurada o rechaza la respuesta enviada, cuando ocurre esa validación durante el ingreso, entonces el intento se detiene de inmediato sin reintentar (para evitar el bloqueo del usuario), no se crea ninguna línea de extracto en Odoo v18.0 y el servicio continúa operativo.

## Plan

- Incorporar en la configuración del servicio el listado de preguntas y respuestas de seguridad predeterminadas para BanescOnline Personal.
- Detectar durante el ingreso al portal web si aparece la pantalla de validación de preguntas de seguridad antes de llegar a la consulta de estados de cuenta.
- Emparejar cada pregunta mostrada por el portal con las respuestas configuradas (tolerando diferencias menores de mayúsculas, acentos o espacios) e ingresarlas en los campos de texto estándar correspondientes para completar la autenticación.
- Continuar sin cambios con la descarga del último estado de cuenta mensual disponible, la extracción híbrida de movimientos (parser local primero con respaldo de IA) y la carga de líneas de extracto en Odoo v18.0.
- Detener el intento de ingreso de forma controlada y sin reintentos automáticos cuando la pregunta no coincida con ninguna configurada o el portal rechace la validación, protegiendo la cuenta contra bloqueos y manteniendo activo el servicio.

## Fuera de alcance

- Interacción con teclados virtuales en pantalla para responder preguntas de seguridad.
- Verificación de doble factor (2FA) por código de correo electrónico o token TOTP (Historia #5).
- Verificación de doble factor (2FA) por código SMS (Historia #6).
- Descarga automática y preguntas de seguridad para los portales de Mercantil y Provincial (Historias #7 y #8).
- Detección dinámica de cuentas y asignación de diarios multimoneda en Odoo (Historia #9).
- Almacenamiento vectorizado del Markdown en PostgreSQL con `pgvector` y control de duplicados entre ejecuciones programadas (Historias #10 y #11).
- Envío de correos de confirmación o alertas de error cuando falle una pregunta de seguridad (Historias #12 y #13).