# SYSERP

Base empresarial modular en Python para ventas, RRHH, contabilidad y cumplimiento fiscal internacional.

## Modulos

- Core: configuracion multi-base de datos, conexion desacoplada, auditoria legal.
- Facturacion:
  - Manejo de multiples listas de precios.
  - Seguridad por empresa, sucursal, proceso y tipo de documento.
  - Reportes y estadisticas por vendedor, zona, grupo de ruta, ruta, tipo de cliente y cliente.
  - Auditoria de todas las transacciones.
  - Interfaz con los modulos de Inventario, Cuentas por Cobrar y Contabilidad.
  - Facturacion en diferentes monedas.
  - Facturacion con cuotas.
  - Control de secuencia de documentos.
  - Facturacion de servicios.
  - Control de impresion y reimpresion de documentos.
  - Reportes de despacho de mercancia.
  - Generacion de formatos 607 y 608 a Excel y TXT DGII.
  - Anulacion automatica de documentos.
  - Facturacion con Cotizacion, Pre-Factura y Conduce.
  - Facturacion para punto de venta y convencional con NCF/eNCF.
  - Envio de facturas eNCF a la DGII (E31, E32, E44, E45, E46).
  - Envio de anulacion de eNCF no usados a la DGII.
  - Manejo de fidelizacion de clientes.
  - Manejo de transportistas y ficha de vehiculos.
  - Reportes para distribucion de mercancia.
  - Envio de facturas PDF por email a clientes.
- Cuentas por cobrar:
  - Seguridad por empresa, sucursal, proceso y tipo de documento.
  - Reportes y estadisticas por vendedor, zona, grupo de ruta, ruta, tipo de cliente y cliente.
  - Auditoria de transacciones del modulo.
  - Enrutamiento de clientes por vendedor, ruta, dia de visita y orden logico.
  - Digitalizacion del expediente de clientes.
  - Facturacion programada por cliente y periodo.
  - Control de entrega de recibos de ingreso a vendedores y cobradores.
  - Manejo de diferentes tipos contables de clientes.
  - Control de cheques devueltos y cheques futuristas.
  - Control de secuencia de documentos.
  - Deposito bancario al registrar pagos de clientes.
  - Aplicacion de documentos con saldo a favor.
  - Generacion automatica de saldos menores por ajustar.
  - Carga de analisis de antiguedad de saldos a Excel.
  - Calculo de comisiones a vendedores y cobradores por diferentes metodos.
  - Reportes de documentos al cobro.
  - Sincronizacion del maestro de clientes entre empresas relacionadas.
  - Interfaz con los modulos de Banco y Contabilidad.
  - Envio de documentos eNCF a la DGII (E33 nota de debito y E34 nota de credito electronica).
  - Financiera: tipos de financiamiento, impresion de pagares, cuotas quincenales/mensuales/anuales, calculo de atraso, cargo por mora e impresion de acto notarial.
- Cuentas por pagar:
  - Maneja seguridad por empresa, sucursal, proceso y tipo de documentos.
  - Auditoria de todas las transacciones.
  - Maneja diferentes tipos contables de proveedores.
  - Proveedores en pesos y otras monedas.
  - Digitalizacion del expediente de los proveedores.
  - Control de secuencia de documentos.
  - Manejo de proveedores informales con asignacion automatica de NCF.
  - Genera solicitudes de pago al modulo de Bancos.
  - Permite generar reportes tanto en pesos como en otras monedas.
  - Aplicacion de documentos con saldo a favor.
  - Generacion automatica de los saldos menores por ajustar.
  - Carga de los analisis de antiguedad de saldos a Excel.
  - Interfaz con los modulos de Activos Fijos, Bancos y Contabilidad.
  - Envio de documentos con eNCF a la DGII (Compras Electronico, E41).
  - Genera aprobacion comercial de eNCF a la DGII.
  - Bloquear/desbloquear pagos a facturas de proveedores.
  - Reversar documentos.
  - Digitalizacion de documentacion diaria (soportes de cada transaccion).
  - Cargar documentos a Excel.
  - Genera el formato 606 tanto a Excel como al TXT de la DGII.
  - Impresion de certificado de retencion a proveedores.
- Activos fijos y diferidos:
  - Seguridad por empresa, sucursal, proceso y tipo de documento.
  - Auditoria de transacciones del modulo.
  - Manejo de diferentes tipos contables de activos fijos.
  - Control de secuencia de documentos.
  - Salida de activos a inventario para facturacion.
  - Metodo de depreciacion por categoria o linea recta.
  - Historico de movimientos de activos.
  - Registro de activos ya depreciados.
  - Traslado de activos entre departamentos y responsables.
  - Inventario de activos.
  - Mejoras y revalorizacion de activos.
  - Manejo de activos diferidos y gastos pagados por anticipado.
  - Creacion de activos por lote.
  - Carga de activos a Excel.
- Inventario y suministro:
  - Seguridad por empresa, sucursal, proceso y tipo de documento.
  - Auditoria de todas las transacciones.
  - Interfaz con los modulos de Cuentas por Pagar, Cuentas por Cobrar y Contabilidad.
  - Reportes de existencia en pesos y en dolares.
  - Control de secuencia de documentos.
  - Devolucion de ventas con comprobantes fiscales/eNCF.
  - Manejo de productos con serie.
  - Transferencia de mercancia entre almacenes.
  - Manejo de productos de Inventario, Suministro y Servicios.
  - Reportes por producto, grupo, linea, sublinea y tipo contable de producto.
  - Multiples empaques por producto.
  - Productos ensamblados o combos.
  - Entrada de produccion.
  - Toma fisica de inventario con carga de conteo fisico desde Excel.
  - Historico de conteo fisico.
  - Envio de eNCF de compras a la DGII (E41).
  - Envio de devolucion con eNCF a la DGII (E34).
- RRHH: empleados, puestos, salarios y base para nomina.
- Nomina: mensual, quincenal y por hora; con impuestos, retenciones y amonestaciones.
- Contabilidad: asientos, costos, inventario contable y cierre mensual/anual.
- Fiscal: motor abstracto con implementaciones para RD (e-CF DGII) y MX (CFDI SAT).
- Reportes: exportacion empresarial en PDF, Excel y CSV.
- Facturas imprimibles: plantilla legal en PDF y ticket termico TXT.
- Web: backend Flask listo para API REST.
- Desktop: cliente PySide/Qt para administracion interna.
- QA: pruebas automaticas y base de certificacion.

## Requisitos

- Python 3.11 o superior
- pip actualizado

## Instalacion

1. Crear y activar entorno virtual.
2. Instalar dependencias base y de desarrollo.
3. Ejecutar pruebas.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .[dev]
python -m pytest -q -p no:cacheprovider
```

Dependencias opcionales:

- Reportes PDF/Excel: `pip install -e .[reports]`
- Cliente desktop Qt: `pip install -e .[desktop]`
- ORM + migraciones versionadas: `pip install -e .[orm]`

## Ejecucion

Backend Flask:

```powershell
python -m syserp.web.app
```

Usar backend con ORM (cualquier motor soportado por SQLAlchemy):

```powershell
$env:SYSERP_DB_URL="sqlite+pysqlite:///syserp_payroll.db"
python -m syserp.web.app
```

Frontend web separado (estatico):

```powershell
cd frontend
python -m http.server 5500
```

Abrir en navegador: `http://127.0.0.1:5500`

Notas:

- Mantener backend y frontend ejecutandose en procesos separados.
- El frontend usa por defecto `http://127.0.0.1:5000` como API.
- En nomina, el frontend permite agregar multiples impuestos, retenciones y bonos.
- El frontend incluye modulo de administracion de usuarios y roles conectado a API backend (`/api/admin/*`).
- Si necesitas restringir CORS en backend, define `SYSERP_CORS_ORIGIN` (por ejemplo `http://127.0.0.1:5500`).

Subir ambos (backend + frontend) con un comando:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\up.ps1
```

Puertos por defecto:

- API: `5000`
- Frontend: `5500`

Opcional (puertos personalizados):

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\up.ps1 -ApiPort 5001 -FrontendPort 5600
```

Opcional (usar ORM con `SYSERP_DB_URL` al subir ambos):

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\up.ps1 -DbUrl "sqlite+pysqlite:///syserp_payroll.db"
```

Desktop Qt:

```powershell
pip install -e ".[desktop]"
python -m syserp.desktop.app
```

Si aparece este error al ejecutar desktop:

```text
ModuleNotFoundError: No module named 'PySide6'
RuntimeError: Install with: pip install -e .[desktop]
```

instala las dependencias opcionales de desktop y vuelve a ejecutar:

```powershell
pip install -e ".[desktop]"
python -m syserp.desktop.app
```

## Migracion de nomina por motor de base de datos

Inicializar esquema SQLite:

```powershell
python -m syserp.hr.migrate_payroll --db sqlite --sqlite-path syserp_payroll.db
```

Generar SQL para PostgreSQL:

```powershell
python -m syserp.hr.migrate_payroll --db postgresql
```

Generar SQL para MySQL:

```powershell
python -m syserp.hr.migrate_payroll --db mysql
```

Migraciones versionadas ORM (multi-motor):

```powershell
python -m syserp.hr.migrate_orm --db-url "sqlite+pysqlite:///syserp_payroll.db"
python -m syserp.hr.migrate_orm --db-url "postgresql+psycopg://user:pass@localhost:5432/syserp"
python -m syserp.hr.migrate_orm --db-url "mysql+pymysql://user:pass@localhost:3306/syserp"
```

Scripts SQL disponibles:

- `db/migrations/payroll_sqlite.sql`
- `db/migrations/payroll_postgresql.sql`
- `db/migrations/payroll_mysql.sql`

## Migracion de cuentas por cobrar por motor de base de datos

Inicializar esquema SQLite:

```powershell
python -m syserp.ar.migrate_ar --db sqlite --sqlite-path syserp_ar.db
```

Generar SQL para PostgreSQL:

```powershell
python -m syserp.ar.migrate_ar --db postgresql
```

Generar SQL para MySQL:

```powershell
python -m syserp.ar.migrate_ar --db mysql
```

Scripts SQL disponibles:

- `db/migrations/ar_sqlite.sql`
- `db/migrations/ar_postgresql.sql`
- `db/migrations/ar_mysql.sql`

## Migracion de cuentas por pagar por motor de base de datos

Inicializar esquema SQLite:

```powershell
python -m syserp.ap.migrate_ap --db sqlite --sqlite-path syserp_ap.db
```

Generar SQL para PostgreSQL:

```powershell
python -m syserp.ap.migrate_ap --db postgresql
```

Generar SQL para MySQL:

```powershell
python -m syserp.ap.migrate_ap --db mysql
```

Scripts SQL disponibles:

- `db/migrations/ap_sqlite.sql`
- `db/migrations/ap_postgresql.sql`
- `db/migrations/ap_mysql.sql`

## Migracion de activos fijos y diferidos por motor de base de datos

Inicializar esquema SQLite:

```powershell
python -m syserp.fa.migrate_fa --db sqlite --sqlite-path syserp_fa.db
```

Generar SQL para PostgreSQL:

```powershell
python -m syserp.fa.migrate_fa --db postgresql
```

Generar SQL para MySQL:

```powershell
python -m syserp.fa.migrate_fa --db mysql
```

Scripts SQL disponibles:

- `db/migrations/fa_sqlite.sql`
- `db/migrations/fa_postgresql.sql`
- `db/migrations/fa_mysql.sql`

## Migracion de facturacion por motor de base de datos

Inicializar esquema SQLite:

```powershell
python -m syserp.billing.migrate_billing --db sqlite --sqlite-path syserp_billing.db
```

Generar SQL para PostgreSQL:

```powershell
python -m syserp.billing.migrate_billing --db postgresql
```

Generar SQL para MySQL:

```powershell
python -m syserp.billing.migrate_billing --db mysql
```

Scripts SQL disponibles:

- `db/migrations/billing_sqlite.sql`
- `db/migrations/billing_postgresql.sql`
- `db/migrations/billing_mysql.sql`

## Migracion de inventario y suministro por motor de base de datos

Inicializar esquema SQLite:

```powershell
python -m syserp.isupply.migrate_isupply --db sqlite --sqlite-path syserp_is.db
```

Generar SQL para PostgreSQL:

```powershell
python -m syserp.isupply.migrate_isupply --db postgresql
```

Generar SQL para MySQL:

```powershell
python -m syserp.isupply.migrate_isupply --db mysql
```

Scripts SQL disponibles:

- `db/migrations/isupply_sqlite.sql`
- `db/migrations/isupply_postgresql.sql`
- `db/migrations/isupply_mysql.sql`

## Seed inicial de seguridad AR

Crear/actualizar rol base de CxC:

```powershell
python -m syserp.admin.seed_ar_security --db-path syserp_admin.db
```

Crear/actualizar rol base de CxC y usuario operativo:

```powershell
python -m syserp.admin.seed_ar_security --db-path syserp_admin.db --user-full-name "Ana Cobros" --user-email "ana.cobros@empresa.com"
```

## API principal

- Healthcheck: `GET /health`
- Calculo fiscal: `POST /api/fiscal/compute`
- Exportacion reportes: `POST /api/reports/export`
- Impresion factura: `POST /api/invoices/print`
- Calculo nomina: `POST /api/hr/payroll/calculate`
- Recibo de pago: `POST /api/hr/payroll/receipt`
- Historial nomina: `GET /api/hr/payroll/history/<employee_id>`
- Descarga recibo firmado: `GET /api/hr/payroll/receipts/<receipt_id>`
- Roles: `GET/POST /api/admin/roles`, `PUT/DELETE /api/admin/roles/<role_id>`
- Usuarios: `GET/POST /api/admin/users`, `PUT/DELETE /api/admin/users/<user_id>`
- Activar/desactivar usuario: `POST /api/admin/users/<user_id>/active`
- Movimiento inventario: `POST /api/accounting/inventory/move`
- Stock por SKU: `GET /api/accounting/inventory/<sku>`
- Asignacion de ruta de clientes: `POST /api/ar/customers/route`
- Documentos de CxC: `POST /api/ar/documents`
- Pago de documentos CxC: `POST /api/ar/payments`
- Antiguedad de saldos CxC: `GET /api/ar/aging`
- Comisiones CxC: `POST /api/ar/commissions/calculate`
- Cuentas por pagar: proveedores `POST /api/ap/suppliers`
- Cuentas por pagar: documentos `POST /api/ap/documents`
- Cuentas por pagar: pagos `POST /api/ap/documents/<document_id>/payments`
- Cuentas por pagar: aplicar saldo a favor `POST /api/ap/credits/apply`
- Cuentas por pagar: ajuste saldo menor `POST /api/ap/documents/<document_id>/adjust-minor-balance`
- Cuentas por pagar: bloqueo/desbloqueo pagos `POST /api/ap/documents/<document_id>/lock`
- Cuentas por pagar: reverso de documento `POST /api/ap/documents/<document_id>/reverse`
- Cuentas por pagar: soportes digitalizados `POST /api/ap/supports`
- Cuentas por pagar: envio eNCF compras (E41) `POST /api/ap/dgii/purchases/encf`
- Cuentas por pagar: aprobacion comercial eNCF `POST /api/ap/dgii/approve`
- Cuentas por pagar: reporte de documentos `GET /api/ap/reports/documents`
- Cuentas por pagar: antiguedad de saldos `GET /api/ap/aging`
- Cuentas por pagar: exportar documentos `GET /api/ap/export/documents`
- Cuentas por pagar: formato DGII 606 `GET /api/ap/dgii/606`
- Cuentas por pagar: certificado de retencion `GET /api/ap/documents/<document_id>/withholding-certificate`
- Cuentas por pagar: auditoria `GET /api/ap/audit`
- Activo fijo: crear activo `POST /api/fa/assets`
- Activo fijo: crear activos por lote `POST /api/fa/assets/batch`
- Activo fijo: depreciar `POST /api/fa/assets/<asset_id>/depreciation`
- Activo fijo: revalorizar `POST /api/fa/assets/<asset_id>/revaluation`
- Activo fijo: trasladar `POST /api/fa/assets/<asset_id>/transfer`
- Activo fijo: salida a inventario `POST /api/fa/assets/<asset_id>/send-to-inventory`
- Activo fijo: inventario `GET /api/fa/assets/inventory`
- Activo fijo: exportacion a Excel/CSV/PDF `GET /api/fa/export/assets`
- Facturacion: listas de precio `POST /api/billing/price-lists`
- Facturacion: crear documento `POST /api/billing/documents`
- Facturacion: imprimir/reimprimir `POST /api/billing/documents/<document_id>/print`
- Facturacion: anular documento `POST /api/billing/documents/<document_id>/cancel`
- Facturacion: envio eNCF a DGII `POST /api/billing/documents/<document_id>/send-dgii`
- Facturacion: DGII 607 `GET /api/billing/dgii/607`
- Facturacion: DGII 608 `GET /api/billing/dgii/608`
- Inventario/Suministro: productos `POST /api/is/products`
- Inventario/Suministro: movimientos `POST /api/is/movements`
- Inventario/Suministro: transferencias `POST /api/is/transfers`
- Inventario/Suministro: devoluciones `POST /api/is/returns`
- Inventario/Suministro: reporte de existencia `GET /api/is/reports/stock`
- Inventario/Suministro: conteo fisico `POST /api/is/physical-counts`
- Inventario/Suministro: DGII E41/E34 `POST /api/is/dgii/purchases/encf`, `POST /api/is/dgii/returns/encf`

Ejemplos completos en `docs/api.md`.

## Casos de uso cubiertos

- Facturacion multi-divisa con base fiscal por pais.
- Impresion de factura en PDF formal y ticket termico TXT.
- Exportacion de reportes en CSV, Excel y PDF.
- Base de trazabilidad legal para auditoria.
- Control de inventario por SKU con entradas, salidas y ajustes.

## Estructura del proyecto

- Arquitectura de modulos: `docs/architecture.md`
- Guia de endpoints y payloads: `docs/api.md`

## Estado actual

- El proyecto implementa base funcional y extensible.
- Frontend web separado del backend, consumiendo API REST por HTTP.
- La certificacion fiscal (timbrado, firma, PAC/OSE, etc.) queda preparada, no finalizada.
- Nomina soporta multiples impuestos, retenciones y bonos, con persistencia de corridas e historial y recibos firmados (hash y firma HMAC).
- Persistencia disponible en dos modos:
- Por defecto: SQLite directo.
- Recomendado para produccion: `SYSERP_DB_URL` con ORM + migraciones versionadas para SQLite, PostgreSQL y MySQL.
- Cuentas por cobrar persiste en SQLite via `SYSERP_AR_DB_PATH` (default: `syserp_ar.db`) y requiere `X-User-Id` para endpoints `/api/ar/*` segun permisos de roles.
- Cuentas por pagar persiste en SQLite via `SYSERP_AP_DB_PATH` (default: `syserp_ap.db`) y requiere `X-User-Id` en endpoints `/api/ap/*` con permisos `ap.*` por proceso/empresa/sucursal/tipo de documento.
- Control de acceso por modulo disponible para Fiscal/Reportes/Ventas/Inventario/Nomina con `SYSERP_ENFORCE_MODULE_SECURITY=1` y permisos por rol (`fiscal.*`, `reports.*`, `sales.*`, `accounting.inventory.*`, `hr.payroll.*` o permisos granulares).
- Seguridad de Administracion (`/api/admin/*`) bajo la misma bandera `SYSERP_ENFORCE_MODULE_SECURITY=1` con permisos `admin.roles.read|write` y `admin.users.read|write` (o `admin.*`).
- Bootstrap controlado para primer administrador: si no existen usuarios y defines `SYSERP_ADMIN_BOOTSTRAP_TOKEN`, debes enviar `X-Bootstrap-Token` para crear el primer rol/usuario.
- Activos fijos y diferidos persiste en SQLite via `SYSERP_FA_DB_PATH` (default: `syserp_fa.db`) y requiere `X-User-Id` en endpoints `/api/fa/*` con permisos `fa.*` por proceso/empresa/sucursal/tipo de documento.
- Facturacion persiste en SQLite via `SYSERP_BILLING_DB_PATH` (default: `syserp_billing.db`) y requiere `X-User-Id` en endpoints `/api/billing/*` con permisos `billing.*` por proceso/empresa/sucursal/tipo de documento.
- Inventario y suministro persiste en SQLite via `SYSERP_IS_DB_PATH` (default: `syserp_is.db`) y requiere `X-User-Id` en endpoints `/api/is/*` con permisos `is.*` por proceso/empresa/sucursal/tipo de documento.

## Notas de seguridad y configuracion

- **Cabecera `X-User-Id`**: En este proyecto la identidad del usuario se envia por cabecera HTTP (`X-User-Id`, opcionalmente `X-Company-Id`, `X-Branch-Id`). Esto es adecuado para **desarrollo, pruebas y demos**. En **produccion** se debe usar autenticacion real (JWT, sesiones, OAuth) y obtener el usuario (y empresa/sucursal) en el backend a partir del token o sesion, no confiando en cabeceras enviadas por el cliente.
- **CORS**: Por defecto se permite cualquier origen (`*`). En produccion define `SYSERP_CORS_ORIGIN` con el origen permitido (p. ej. `https://app.empresa.com`). Si `FLASK_ENV=production` o `SYSERP_ENV=production` y no se define `SYSERP_CORS_ORIGIN`, no se enviara cabecera CORS.
- **Esquema de base de datos**: En arranque la aplicacion ejecuta `init_schema()` en cada modulo (tablas `CREATE IF NOT EXISTS`). Para entornos donde se usan **solo migraciones versionadas**, define `SYSERP_SKIP_INIT_SCHEMA=1` para no ejecutar `init_schema()` al iniciar. La configuracion se centraliza en variables de entorno; ver `syserp.config`.
