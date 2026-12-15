## Contexto
Automatización en segundo plano para analistas contables y tesoreros que detecta correos bancarios de Banesco, Mercantil y Provincial, convierte sus estados de cuenta (TXT/PDF) a Markdown, los resguarda vectorizados para historial auditable y futuras consultas con IA, y carga sus movimientos en Odoo v18.0 vía XML-RPC listos para conciliar.
Stack: Python 3.12+, IMAP/SMTP, PostgreSQL con pgvector, extracción local TXT/PDF + API de IA agnóstica por configuración (extracción y embeddings), xmlrpc.client (Odoo v18.0), completamente dockerizado.
Decisiones costosas: Multi-moneda (cuentas en distintas divisas por banco/diario en Odoo).

## Backlog
1. Como analista contable, quiero que al llegar un correo de Banesco con un estado de cuenta en TXT sus movimientos se carguen automáticamente como líneas de extracto en el diario correspondiente de Odoo, para tenerlos listos para conciliar sin carga manual.
2. Como analista contable, quiero que los estados de cuenta recibidos en PDF también se conviertan y carguen en Odoo, para automatizar la conciliación sin depender del formato que envíe el banco. Requiere: #1
3. Como analista contable, quiero que los estados de cuenta enviados por Mercantil se detecten y carguen automáticamente en su diario correspondiente de Odoo, para centralizar también los movimientos de este banco. Requiere: #1
4. Como analista contable, quiero que los estados de cuenta enviados por Provincial se detecten y carguen automáticamente en su diario correspondiente de Odoo, para cubrir los tres bancos del MVP. Requiere: #1
5. Como analista contable, quiero que los estados de cuenta de cuentas en distintas divisas se registren en el diario y moneda correspondientes de Odoo, para conciliar cuentas multimoneda sin errores de asignación. Requiere: #1
6. Como analista contable, quiero que cada estado de cuenta convertido a Markdown quede almacenado vectorizado como histórico auditable, para resguardar el respaldo documental y habilitar futuras consultas con IA. Requiere: #1
7. Como analista contable, quiero que se identifiquen y omitan estados de cuenta ya procesados anteriormente, para evitar cargar movimientos duplicados en Odoo. Requiere: #6
8. Como analista contable, quiero recibir un correo de confirmación cada vez que un estado de cuenta se cargue correctamente en Odoo, para saber qué extractos están listos para conciliar sin revisar el sistema manualmente. Requiere: #1
9. Como analista contable, quiero recibir un correo de alerta cuando falle la descarga, extracción o carga de un estado de cuenta, para intervenir a tiempo y evitar saldos desactualizados. Requiere: #1