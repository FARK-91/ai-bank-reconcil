# Alineación Dual-Track y Contrato Gate 0 — Equipo Track A (MVP 1: Ingesta Bancaria)

**De:** Project Management  
**Para:** Equipo de Desarrollo — Track A (MVP 1)  
**Fecha:** 2026-12-30  
**Asunto:** Ejecución en paralelo con Track B (MVP 2), gobernanza del Contrato Gate 0 y repositorio `treasury-contracts`

---

## 1. Contexto y Confirmación de Alcance

Como se registró en `MEMORY.md`, un segundo equipo independiente (**Track B / MVP 2**) está iniciando en paralelo la construcción de la Webapp y el Agente de IA para conciliación bancaria transaccional sobre Odoo v18.0 (con arquitectura agnóstica para futuros ERPs).

Puntos clave para su tranquilidad operativa:
* **Su alcance y backlog (13 historias) no cambian.** Continúen enfocados al 100% en el cierre de la Historia #4 (portal Banesco) y los portales restantes.
* **Cero bloqueos:** Track B trabajará de forma desacoplada con datos semilla (*seeds*) en su entorno local y diarios aislados en Odoo Staging hasta que ustedes lleguen a las Historias `#9`, `#10` y `#11`.
* **Repositorios independientes:** Cada equipo mantiene su propio repositorio. Ningún equipo importará código ni dependencias pesadas del otro.

---

## 2. Cómo operaremos el Gate 0 (Sin frenar el Sprint actual)

Para evitar retrabajo cuando ambos frentes converjan en las Historias `#9`, `#10` y `#11`, aplicaremos una regla **Contract-First** con roles claros:

1. **Track B redacta el borrador inicial** del contrato dentro de su propia Historia #1 (sin crear historias burocráticas aparte) y lo subirá como un Pull Request en un tercer repositorio ultraliviano llamado **`treasury-contracts`**.
2. **Track A tiene revisión técnica obligatoria (30–45 min):** Antes de que ese PR se apruebe, el referente técnico de Track A lo revisará contra la realidad de los extractos bancarios y de `OdooClient` (`xmlrpc.client`).
3. **PM aprueba y congela la versión `v1.0.0`:** Una vez conformes ambos equipos, se etiqueta `v1.0.0`. Track B avanza con sus *seeds* y Track A adopta ese paquete versionado únicamente cuando inicie las Historias `#9`, `#10` y `#11`.

---

## 3. Repositorio Ultraliviano Propuesto: `treasury-contracts`

Para evitar colisiones de código o migraciones entre repositorios separados, el contrato vivirá en un repositorio mínimo que ambos proyectos instalarán por tag de Git (`git+https://.../treasury-contracts.git@v1.0.0`), sin lógica de negocio y con Pydantic como única dependencia:

```text
treasury-contracts/
├── CONTRACT-GATE0.md              # Reglas, diccionario de campos y control de cambios
├── sql/
│   └── ingestion_v1.sql           # DDL oficial de las tablas compartidas (esquema ingestion)
├── src/treasury_contracts/
│   ├── models.py                  # Contratos Pydantic (BankMovementContract, StatementDocContract)
│   └── hashing.py                 # Función pura determinística para compute_dedup_hash()
└── pyproject.toml                 # Empaquetado mínimo (solo Pydantic, 0 dependencias pesadas)
```

---

## 4. Propiedad de Base de Datos y Aislamiento en Staging

Ambos servicios compartirán la instancia de PostgreSQL (`pgvector`) en Staging y Producción, pero con **fronteras estrictas**:

* **Esquema `ingestion` (Propiedad de Track A):** Tablas `bank_movements`, `statement_documents` (`.md` + embeddings `pgvector`), `bank_accounts` y `sync_runs`. Solo Track A tiene permisos de escritura (`svc_ingestion`) y gestiona sus migraciones (`alembic_version_ingestion`) alineadas al DDL de `treasury-contracts`. Track B solo tendrá permiso de lectura (`SELECT`).
* **Esquema `reconciliation` (Propiedad de Track B):** Privado de la Webapp. Track A no necesita conocerlo ni acceder a él.
* **Odoo Staging:** Se asignarán diarios bancarios exclusivos para pruebas de ingesta (Track A) y diarios separados para pruebas de conciliación (Track B) para evitar contaminación de datos.

---

## 5. Decisiones y Acciones Esperadas de Track A

1. **No detener la Historia #4:** Mantener el foco actual en el portal de Banesco.
2. **Revisar el PR inicial de `treasury-contracts` (cuando Track B lo abra):** Validar los 5 puntos críticos contra sus extractos reales y Odoo v18.0:
   * Captura y tipo de dato de `erp_statement_line_id` (ID retornado por `account.bank.statement.line` vía XML-RPC).
   * Formato de `bank_account_number` y `currency` (Historia #9).
   * Estructura de persistencia del `.md` completo y dimensión de embeddings en `pgvector` (Historia #10).
   * Regla determinística de `compute_dedup_hash()` en `hashing.py` (Historia #11), considerando referencias repetidas el mismo día (pagos móviles/comisiones o `00000000000`).
   * Precisión decimal (`NUMERIC(18,2)`) y convención de signos (cargos negativos / abonos positivos).
3. **Confirmar el diario de Odoo Staging** que utilizarán exclusivamente para pruebas de ingesta.
4. **Proponer mejoras técnicas oportunas:** Si durante el avance detectan mejoras que faciliten la futura integración (por ejemplo, exponer el pipeline para invocación asíncrona además de `--once`), compártanlas en la revisión del PR o en `MEMORY.md`.