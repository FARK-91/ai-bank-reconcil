# Historia #14

## Historia

Como analista contable, quiero enviar un estado de cuenta de Banesco Empresas en PDF a la bandeja de correo configurada y que sus movimientos se carguen automáticamente en el diario de Banesco en Odoo, para conciliar cuentas corporativas sin carga manual. *(Requiere: #2)*

## Criterios de aceptación

- [ ] Dado que envío a la bandeja de correo configurada un mensaje nuevo con un estado de cuenta de Banesco Empresas en PDF multipágina, cuando la automatización procesa la bandeja con la recepción por correo activa, entonces todos los movimientos del documento aparecen registrados como líneas de extracto en el diario de Banesco en Odoo v18.0 con su fecha completa, referencia, descripción íntegra (incluyendo descripciones divididas en varias líneas o continuadas en la página siguiente) y monto con signo correcto (notas de crédito positivas y notas de débito negativas), verificando previamente la continuidad del saldo entre movimientos consecutivos.
- [ ] Dado que llegan a la bandeja de correo estados de cuenta de Banesco Empresas junto con estados de cuenta de Banesco Personal (en PDF o TXT), cuando la automatización procesa la bandeja, entonces ambos formatos se reconocen automáticamente y sus movimientos se cargan en el diario de Banesco en Odoo v18.0 sin afectar el funcionamiento previo de Banesco Personal ni de TXT.
- [ ] Dado que llega a la bandeja configurada un archivo PDF de Banesco Empresas ilegible, sin movimientos bancarios o cuya extracción no logra preservar la continuidad de saldos tras aplicar el respaldo configurado, cuando la automatización procesa la bandeja, entonces el archivo se omite sin crear líneas parciales ni inconsistentes en Odoo v18.0 y sin detener el procesamiento del resto de la bandeja.

## Plan

- Detectar automáticamente el formato de estado de cuenta de Banesco Empresas dentro del puerto puro de extracción, diferenciándolo del formato de Banesco Personal y de archivos en texto plano.
- Incorporar la extracción local determinística para el diseño multipágina de Banesco Empresas (sin encabezados repetidos tras la primera página), convirtiendo fechas en texto español a formato estándar, asignando el signo según el tipo de movimiento y reconstruyendo descripciones partidas entre líneas o saltos de página.
- Verificar la continuidad matemática del saldo entre cada fila consecutiva extraída localmente para detectar de inmediato filas omitidas o cambios de plantilla antes de cargar en el ERP.
- Mantener la estrategia híbrida en el puerto puro de extracción para activar el respaldo con IA (y conservar la representación en Markdown) cuando el analizador local no extraiga movimientos o detecte una ruptura de saldos, omitiendo la carga si no se obtiene una extracción íntegra.
- Reutilizar la carga vigente hacia el diario compartido de Banesco en Odoo v18.0 únicamente con movimientos válidos y verificar la no regresión de los flujos previos de Banesco Personal (PDF y TXT).

## Fuera de alcance

- Descarga automática desde el portal web de Banesco Empresas (la versión UAT opera únicamente por bandeja de correo).
- Estados de cuenta de Banco Mercantil (Historia #15) y Provincial (Historia #8).
- Asignación dinámica de diarios por cuenta o múltiples divisas (Historia #9).
- Persistencia vectorizada del Markdown en PostgreSQL y control automático de extractos duplicados (Historias #10 y #11).
- Correos de confirmación de carga o alertas de error (Historias #12 y #13).