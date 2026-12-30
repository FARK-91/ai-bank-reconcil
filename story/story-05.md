## Historia #5

Como analista contable, quiero que el ingreso automático al portal bancario complete la verificación de doble factor cuando el código llegue por correo o provenga de un token configurado, para descargar estados de cuenta sin intervención manual en esos escenarios. *(Requiere: #3)*

## Criterios de aceptación

- [ ] Dado que el switch de descarga en portal para Banesco está activado y el doble factor está configurado por correo electrónico sobre la bandeja configurada, cuando el portal bancario solicita un código de verificación durante el ingreso, entonces la automatización lee el código recién recibido, completa la autenticación, descarga el último estado de cuenta mensual disponible y registra sus movimientos como líneas de extracto en el diario de Banesco en Odoo v18.0.
- [ ] Dado que el switch de descarga en portal para Banesco está activado y el doble factor está configurado mediante semilla de token, cuando el portal bancario solicita un código de verificación durante el ingreso, entonces la automatización genera el código vigente, completa la autenticación, descarga el último estado de cuenta mensual disponible y registra sus movimientos como líneas de extracto en el diario de Banesco en Odoo v18.0.
- [ ] Dado que el portal bancario solicita verificación de doble factor pero el código por correo no llega dentro del tiempo máximo de espera configurado, el método de doble factor no está configurado o el portal rechaza el código ingresado, cuando ocurre esa situación, entonces el intento se detiene de inmediato sin reintentos automáticos (para evitar el bloqueo de la cuenta), no se crea ninguna línea de extracto en Odoo v18.0 y el servicio continúa operativo.

## Plan

- Incorporar en el entorno contenedorizado la generación de códigos temporales por token y la configuración por banco del método de doble factor (correo o token), los filtros de remitente/asunto sobre la misma bandeja de correo configurada y el tiempo máximo de espera (90 segundos por defecto).
- Detectar durante el ingreso al portal bancario la pantalla de verificación de doble factor antes de acceder a la consulta de estados de cuenta, conservando sin cambios el flujo cuando el portal no solicite esta validación.
- Ampliar el cliente de correo existente para consultar únicamente mensajes nuevos recibidos tras iniciar el ingreso y extraer el código de verificación, o generar el código vigente a partir de la semilla configurada según el método activo.
- Enviar el código en la pantalla de verificación del portal para completar la autenticación y continuar con la descarga del último estado de cuenta mensual disponible, la extracción híbrida de movimientos y la carga en Odoo v18.0.
- Detener el intento de ingreso de forma controlada y sin reintentos automáticos ante vencimiento del tiempo de espera, ausencia de configuración o rechazo del código por parte del portal, protegiendo la cuenta contra bloqueos y manteniendo activo el servicio.

## Fuera de alcance

- Verificación de doble factor mediante código SMS o recepción por webhook externo (Historia #6).
- Aprobaciones interactivas en aplicación móvil (notificaciones push), tokens físicos sin semilla configurable o configuración de un buzón IMAP independiente para códigos OTP.
- Descarga automática y doble factor para los portales de Mercantil y Provincial (Historias #7 y #8).
- Detección dinámica de cuentas y asignación de diarios multimoneda en Odoo (Historia #9).
- Almacenamiento vectorizado del Markdown en PostgreSQL con `pgvector` y control de duplicados (Historias #10 y #11).
- Correos de confirmación de carga o alertas de error cuando falle la verificación de doble factor (Historias #12 y #13).