# SYSERP

Base empresarial modular en Python para ventas, RRHH, contabilidad y cumplimiento fiscal internacional.

## Modulos

- Core: configuracion multi-base de datos, conexion desacoplada, auditoria legal.
- Ventas: facturacion, multi-divisa y base para facturacion electronica.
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

## API principal

- Healthcheck: `GET /health`
- Calculo fiscal: `POST /api/fiscal/compute`
- Exportacion reportes: `POST /api/reports/export`
- Impresion factura: `POST /api/invoices/print`
- Calculo nomina: `POST /api/hr/payroll/calculate`
- Recibo de pago: `POST /api/hr/payroll/receipt`
- Historial nomina: `GET /api/hr/payroll/history/<employee_id>`
- Descarga recibo firmado: `GET /api/hr/payroll/receipts/<receipt_id>`
- Movimiento inventario: `POST /api/accounting/inventory/move`
- Stock por SKU: `GET /api/accounting/inventory/<sku>`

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
