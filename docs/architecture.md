# Arquitectura SYSERP

## Nucleo (CORE)

- Configuracion multi-DB: PostgreSQL, MySQL, SQLite.
- Capa desacoplada de conexion (`core/db.py`).
- Auditoria legal y trazabilidad (`core/audit.py`).
- Objetivo: separar infraestructura de logica de dominio.

## Ventas

- Facturacion base (`sales/invoicing.py`).
- Soporte multi-divisa por entidad `Money`.
- Punto de integracion para facturacion electronica via modulo fiscal.
- Impresion de factura legal/ticket (`sales/printing.py`).
- Objetivo: soportar ciclo de venta desde linea de factura hasta salida imprimible.

## Recursos Humanos

- Entidades de empleado, puesto y salario.
- Servicio base de nomina por periodicidad (`hr/payroll.py`).
- Soporte de pago quincenal (`biweekly` / `quincenal`).
- Soporte de pago mensual y por hora.
- Impuestos y retenciones configurables por regla porcentual.
- Amonestaciones con impacto economico en nomina (`hr/discipline.py`).
- Persistencia de nomina e historial en SQLite (`hr/persistence.py`).
- Recibos de pago firmados con hash SHA-256 y firma HMAC.
- Migraciones SQL para PostgreSQL/MySQL/SQLite (`db/migrations/`).
- Comando de inicializacion de esquema: `python -m syserp.hr.migrate_payroll --db <engine>`.
- Lista para extender a nomina, vacaciones, control horario y cumplimiento laboral.
- Objetivo: consolidar base de datos laboral para procesos de pago y gestion interna.

## Contabilidad

- Asientos contables y libro mayor.
- Cierres mensuales/anuales.
- Base para IFRS/GAAP (extensible por norma y pais).
- Objetivo: trazabilidad financiera y preparacion para estados y cierres.

## Fiscal internacional

- Motor fiscal abstracto (`fiscal/engine.py`).
- Implementacion Republica Dominicana: e-CF / DGII.
- Implementacion Mexico: CFDI / SAT.
- Selector automatico por pais (`CountryTaxSelector`).
- Objetivo: permitir nuevas jurisdicciones sin romper el dominio de ventas.

## Reportes empresariales

- Servicio de exportacion (`reports/service.py`) para CSV, Excel y PDF.
- Endpoint web de descarga: `POST /api/reports/export`.
- Objetivo: salida transversal para administracion, auditoria y operacion.

## Web corporativo

- Backend Flask (`web/app.py`) con endpoints de salud y calculo fiscal.
- Endpoint de impresion de facturas: `POST /api/invoices/print` (`pdf`/`txt`).
- Endpoint de calculo de nomina: `POST /api/hr/payroll/calculate`.
- Endpoint de recibo de pago: `POST /api/hr/payroll/receipt` (`pdf`/`excel`/`csv`/`txt`).
- Endpoint de historial de corridas: `GET /api/hr/payroll/history/<employee_id>`.
- Endpoint de descarga por id de recibo: `GET /api/hr/payroll/receipts/<receipt_id>`.
- Preparado para frontend React/Vue consumiendo API REST.
- Objetivo: exponer servicios de negocio por HTTP para clientes web y terceros.

## Escritorio corporativo

- Cliente PySide6 (`desktop/app.py`).
- Base para modulos administrativos y contables internos.
- Objetivo: operacion interna de alto volumen con UX de escritorio.

## QA y certificacion

- Pruebas unitarias en `tests/`.
- Base documental para auditoria externa e ISO.
- Objetivo: control de calidad automatizado y evidencia de cumplimiento.

## Flujo funcional resumido

1. Ventas construye una factura (lineas, cliente, emisor).
2. Fiscal selecciona motor por pais y calcula impuesto.
3. Sales Printing genera salida PDF o ticket termico.
4. Reports exporta datasets administrativos (CSV/Excel/PDF).
5. Core Audit registra trazabilidad de eventos relevantes.
