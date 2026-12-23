# Historia #3

## Historia

Como analista contable, quiero activar o desactivar mediante un switch por banco la descarga programada del estado de cuenta desde el portal web en lugar de la recepción por correo (iniciando con Banesco), para elegir entre extracción automática en portal o envío manual por bandeja. *(Requiere: #1)*

## Estado

Cerrada (2026-12-23) — 27/27 pruebas unitarias en verde (5/5 de Historia #3), Playwright + Chromium headless operativos en Docker, VM1 y VM3 segura verificadas en Docker, y `/code-review` aprobado (`Ready to commit`). VM2 (ingreso real a BanescOnline Personal) diferida a Historia #4 por requerir preguntas de seguridad.

## Criterios de aceptación

- [x] Dado que el switch de descarga en portal para Banesco está activado y las credenciales de acceso están configuradas, cuando se ejecuta el ciclo programado, entonces el último estado de cuenta mensual disponible se descarga desde BanescOnline Personal y sus movimientos quedan registrados como líneas de extracto en el diario de Banesco en Odoo v18.0 con fecha completa, referencia, concepto y monto con signo.
- [x] Dado que el switch de descarga en portal para Banesco está desactivado, cuando se ejecuta el ciclo de automatización, entonces no se intenta ingresar a BanescOnline Personal y los estados de cuenta enviados por correo electrónico continúan procesándose y cargándose normalmente en Odoo v18.0.
- [x] Dado que el switch de descarga en portal para Banesco está activado pero el acceso a BanescOnline Personal falla o no existe un estado de cuenta mensual disponible para descargar, cuando se ejecuta el ciclo programado, entonces no se crea ninguna línea de extracto en Odoo v18.0 y el servicio continúa operativo para el siguiente ciclo.

## Plan

- Incorporar en el entorno contenedorizado la automatización de navegador en modo headless junto con la configuración por banco para el switch booleano, la frecuencia programada y las credenciales de BanescOnline Personal.
- Unificar el contrato de origen de extractos y enrutar el origen de Banesco según su switch: cuando esté desactivado conservar sin cambios la recepción por correo electrónico y cuando esté activado ejecutar la descarga desde el portal web.
- Implementar el flujo básico de ingreso a BanescOnline Personal (usuario y contraseña) y la consulta y descarga del último período mensual disponible.
- Conectar el archivo descargado directamente con el flujo vigente de extracción de movimientos (parser local determinístico primero con respaldo de IA) y carga de líneas de extracto en el diario de Banesco en Odoo v18.0.
- Manejar de forma controlada los fallos de conexión, autenticación o ausencia de estado de cuenta disponible en el portal para omitir la carga en Odoo sin interrumpir la ejecución programada del servicio.

## Fuera de alcance

- Acceso a BanescOnline Empresa o selección manual de períodos históricos distintos al último mes disponible.
- Respuesta automática a preguntas de seguridad predeterminadas del portal bancario (Historia #4).
- Verificación de doble factor (2FA) por código de correo electrónico o token TOTP (Historia #5).
- Verificación de doble factor (2FA) por código SMS (Historia #6).
- Switch y descarga automática para los portales de Mercantil y Provincial (Historias #7 y #8).
- Detección dinámica de cuentas y asignación de diarios multimoneda en Odoo (Historia #9).
- Almacenamiento vectorizado del Markdown en PostgreSQL con `pgvector` y control de duplicados entre ejecuciones programadas (Historias #10 y #11).
- Correos de confirmación de carga o alertas de error por fallos de acceso al portal (Historias #12 y #13).