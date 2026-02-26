# API SYSERP

Base URL local: `http://127.0.0.1:5000`

## 1) Healthcheck

Endpoint: `GET /health`

Respuesta 200:

```json
{
  "status": "ok",
  "service": "syserp-web"
}
```

## 2) Calculo fiscal por pais

Endpoint: `POST /api/fiscal/compute`

Request:

```json
{
  "invoice_id": "INV-001",
  "country_code": "DO",
  "subtotal": 1000
}
```

Respuesta 200 (ejemplo DO):

```json
{
  "tax_amount": "180.00",
  "fiscal_document_type": "e-CF",
  "provider": "DGII"
}
```

## 3) Exportacion de reportes

Endpoint: `POST /api/reports/export`

Request:

```json
{
  "title": "Ventas Enero",
  "file_name": "ventas_enero",
  "format": "csv",
  "columns": ["invoice_id", "cliente", "total"],
  "rows": [
    {"invoice_id": "INV-001", "cliente": "ACME", "total": 1000},
    {"invoice_id": "INV-002", "cliente": "Globex", "total": 1250}
  ]
}
```

`format` soportado:

- `csv`
- `excel` o alias `xlsx`
- `pdf`

Respuesta:

- Archivo descargable con `Content-Disposition: attachment`.

## 4) Impresion de facturas

Endpoint: `POST /api/invoices/print`

Request:

```json
{
  "format": "pdf",
  "logo_path": "C:/ruta/opcional/logo.png",
  "invoice": {
    "invoice_id": "FAC-1001",
    "customer_id": "C-001",
    "country_code": "DO",
    "issuer": {
      "name": "Mi Empresa SRL",
      "tax_id": "131000000",
      "address": "Santo Domingo",
      "country_code": "DO"
    },
    "customer": {
      "name": "Cliente Demo",
      "tax_id": "101000000",
      "address": "Santo Domingo",
      "country_code": "DO"
    },
    "fiscal": {
      "document_type": "e-CF",
      "fiscal_sequence": "E310000001",
      "issue_date": "2026-02-15",
      "payment_terms": "Credito 30 dias"
    },
    "lines": [
      {
        "sku": "A1",
        "description": "Servicio contable",
        "quantity": 1,
        "unit_price": {
          "amount": 1000,
          "currency": "DOP"
        }
      }
    ]
  }
}
```

`format` soportado:

- `pdf` (factura formal)
- `txt` (ticket termico)

Respuesta:

- Archivo descargable (`.pdf` o `.txt`).

## 5) Calculo de nomina

Endpoint: `POST /api/hr/payroll/calculate`

Request:

```json
{
  "employee": {
    "employee_id": "EMP-001",
    "full_name": "Ana Perez",
    "position": {
      "position_id": "POS-01",
      "title": "Contador",
      "department": "Finanzas"
    },
    "salary": {
      "amount": 50000,
      "currency": "DOP",
      "periodicity": "monthly"
    },
    "active": true
  },
  "tax_rules": [
    {"name": "ISR", "rate": 0.1},
    {"name": "Seguro Laboral", "rate": 0.02}
  ],
  "withholding_rules": [
    {"name": "AFP", "rate": 0.03}
  ],
  "bonuses": [
    {"name": "Bono productividad", "amount": 2500},
    {"name": "Bono puntualidad", "amount": 500}
  ],
  "fixed_deductions": [
    {"name": "Seguro Medico", "amount": 500}
  ],
  "disciplinary_actions": [
    {
      "action_id": "AM-001",
      "reason": "Amonestacion por tardanza",
      "penalty_type": "fixed",
      "penalty_value": 300,
      "action_date": "2026-02-15",
      "active": true
    }
  ],
  "persist": true
}
```

Notas:

- `salary.periodicity` soporta `monthly`, `biweekly`, `quincenal`, `hourly`.
- Para `hourly`, enviar `worked_hours`.
- Puedes enviar multiples `tax_rules`, `withholding_rules` y `bonuses`.
- `penalty_type` soporta `fixed` y `percentage`.
- `persist=true` guarda corrida de nomina y retorna `run_id`.

## 6) Recibo de pago (reporte)

Endpoint: `POST /api/hr/payroll/receipt`

Request:

```json
{
  "format": "pdf",
  "persist": true,
  "run_id": "opcional-run-id-preexistente",
  "file_name": "recibo_emp001_2026_02",
  "employee": {
    "employee_id": "EMP-001",
    "full_name": "Ana Perez",
    "position": {
      "position_id": "POS-01",
      "title": "Contador",
      "department": "Finanzas"
    },
    "salary": {
      "amount": 50000,
      "currency": "DOP",
      "periodicity": "monthly"
    }
  },
  "tax_rules": [
    {"name": "ISR", "rate": 0.1}
  ],
  "withholding_rules": [
    {"name": "AFP", "rate": 0.03}
  ]
}
```

`format` soportado:

- `pdf`
- `excel` o `xlsx`
- `csv`
- `txt`

Respuesta:

- Archivo descargable con el recibo de pago.
- Si `persist=true`, incluye headers:
- `X-Receipt-Id`
- `X-Receipt-SHA256`
- `X-Receipt-Signature`
- `X-Payroll-Run-Id`

## 7) Historial de nomina por empleado

Endpoint: `GET /api/hr/payroll/history/<employee_id>?limit=50`

Respuesta 200:

```json
[
  {
    "run_id": "uuid",
    "employee_id": "EMP-001",
    "period_type": "monthly",
    "gross_pay": "50000.00",
    "net_pay": "43000.00",
    "currency": "DOP",
    "created_at": "2026-02-15T20:10:00+00:00",
    "metadata": {}
  }
]
```

## 8) Descarga de recibo por id

Endpoint: `GET /api/hr/payroll/receipts/<receipt_id>`

Respuesta:

- Archivo almacenado del recibo.
- Incluye headers de verificacion (`X-Receipt-SHA256`, `X-Receipt-Signature`).

## 9) Movimiento de inventario

Endpoint: `POST /api/accounting/inventory/move`

Request:

```json
{
  "sku": "SKU-001",
  "movement_type": "inbound",
  "quantity": 15,
  "reason": "Compra proveedor"
}
```

`movement_type` soportado:

- `inbound`
- `outbound`
- `adjustment` (cantidad positiva o negativa)

Respuesta 200:

```json
{
  "movement": {
    "movement_id": "uuid",
    "sku": "SKU-001",
    "movement_type": "inbound",
    "quantity": "15.00",
    "reason": "Compra proveedor",
    "happened_at": "2026-02-15T20:10:00+00:00"
  },
  "snapshot": {
    "sku": "SKU-001",
    "available_quantity": "15.00"
  }
}
```

## 10) Consulta de stock por SKU

Endpoint: `GET /api/accounting/inventory/<sku>`

Respuesta 200:

```json
{
  "sku": "SKU-001",
  "available_quantity": "12.00",
  "movements": [
    {
      "movement_id": "uuid",
      "movement_type": "inbound",
      "quantity": "15.00",
      "reason": "Compra proveedor",
      "happened_at": "2026-02-15T20:10:00+00:00"
    },
    {
      "movement_id": "uuid",
      "movement_type": "outbound",
      "quantity": "3.00",
      "reason": "Venta",
      "happened_at": "2026-02-15T20:11:00+00:00"
    }
  ]
}
```

## 11) Administracion de roles

Endpoint listado: `GET /api/admin/roles`

Endpoint crear: `POST /api/admin/roles`

Endpoint actualizar: `PUT /api/admin/roles/<role_id>`

Endpoint eliminar: `DELETE /api/admin/roles/<role_id>`

Request crear/actualizar:

```json
{
  "name": "Administrador",
  "permissions": ["users.read", "users.write", "roles.write"]
}
```

## 12) Administracion de usuarios

Endpoint listado: `GET /api/admin/users`

Endpoint crear: `POST /api/admin/users`

Endpoint actualizar: `PUT /api/admin/users/<user_id>`

Endpoint eliminar: `DELETE /api/admin/users/<user_id>`

Endpoint activar/desactivar: `POST /api/admin/users/<user_id>/active`

Request crear/actualizar:

```json
{
  "full_name": "Ana Perez",
  "email": "ana@empresa.com",
  "status": "active",
  "active": true,
  "role_ids": ["uuid-role-1"]
}
```

Request activar/desactivar:

```json
{
  "active": false
}
```

## 13) Cuentas por cobrar - asignacion de ruta

Endpoint: `POST /api/ar/customers/route`

Headers requeridos en todos los endpoints `api/ar/*`:

- `X-User-Id: <user_id>`

Permisos requeridos por seguridad:

- Proceso: `ar.<proceso>.<accion>` (ej. `ar.documents.write`).
- Empresa: `ar.company.<company_id>` o wildcard (`ar.company.*`).
- Sucursal: `ar.branch.<branch_id>` o wildcard (`ar.branch.*`).
- Tipo de documento (cuando aplica): `ar.document_type.<document_type>`.

Control por modulo (opcional):

- Activar con `SYSERP_ENFORCE_MODULE_SECURITY=1`.
- Requiere `X-User-Id` para endpoints de Fiscal/Reportes/Ventas/Inventario/Nomina.
- Permisos por endpoint:
- `fiscal.compute`
- `reports.export`
- `sales.invoices.print`
- `accounting.inventory.read`
- `accounting.inventory.write`
- `hr.payroll.calculate`
- `hr.payroll.history.read`
- `hr.payroll.receipt`
- `hr.payroll.receipt.read`

Administracion (`/api/admin/*`) con seguridad activada:

- Permisos por endpoint:
- `admin.roles.read`
- `admin.roles.write`
- `admin.users.read`
- `admin.users.write`
- Wildcard: `admin.*`
- Bootstrap inicial:
- Si no hay usuarios y existe `SYSERP_ADMIN_BOOTSTRAP_TOKEN`, `POST /api/admin/roles` y `POST /api/admin/users` requieren header `X-Bootstrap-Token`.

Seed recomendado para arrancar seguridad AR:

```powershell
python -m syserp.admin.seed_ar_security --db-path syserp_admin.db --user-full-name "Ana Cobros" --user-email "ana.cobros@empresa.com"
```

Request:

```json
{
  "customer_id": "CUST-001",
  "seller_id": "SELL-01",
  "route_group": "NORTE",
  "route_id": "R-01",
  "visit_day": "monday",
  "visit_order": 2,
  "zone": "N1",
  "customer_type": "retail"
}
```

## 14) Cuentas por cobrar - documentos

Endpoint crear: `POST /api/ar/documents`

Endpoint documentos al cobro: `GET /api/ar/documents/collection`

Request crear:

```json
{
  "document_type": "invoice",
  "company_id": "EMP-01",
  "branch_id": "SUC-01",
  "customer_id": "CUST-001",
  "seller_id": "SELL-01",
  "route_id": "R-01",
  "issue_date": "2026-02-01",
  "due_date": "2026-02-15",
  "amount": 1500,
  "fiscal_code": "E310000010",
  "notes": "Factura de servicios"
}
```

`document_type` soportado:

- `invoice`
- `debit_note`
- `credit_note`

## 15) Cuentas por cobrar - pagos, saldo a favor y control de cobradores

Endpoint pago: `POST /api/ar/payments`

Endpoint aplicar saldo a favor: `POST /api/ar/credits/apply`

Endpoint balance de saldo a favor: `GET /api/ar/credits/<customer_id>`

Endpoint control de documentos por cobrador: `GET /api/ar/collectors/<collector_id>/documents`

Request pago:

```json
{
  "document_id": "uuid",
  "amount": 1200,
  "payment_method": "cash",
  "collector_id": "COLL-01",
  "bank_deposit": true
}
```

Notas:

- Si `amount` supera el pendiente, el excedente pasa a saldo a favor del cliente.
- Si `bank_deposit=true`, la respuesta incluye `bank_deposit_id`.

## 16) Cuentas por cobrar - cheques futuros y devueltos

Endpoint registrar cheque futuro: `POST /api/ar/checks/future`

Endpoint aplicar cheques vencidos: `POST /api/ar/checks/future/apply`

Endpoint registrar cheque devuelto: `POST /api/ar/checks/bounced`

Request cheque futuro:

```json
{
  "customer_id": "CUST-001",
  "document_id": "uuid",
  "amount": 500,
  "check_number": "CHK-001",
  "due_on": "2026-03-01"
}
```

## 17) Cuentas por cobrar - facturacion programada, antiguedad y comisiones

Endpoint facturacion programada: `POST /api/ar/billing/schedule`

Endpoint antiguedad de saldos: `GET /api/ar/aging?as_of=2026-03-20`

Endpoint comisiones: `POST /api/ar/commissions/calculate`

Endpoint sync maestro clientes: `POST /api/ar/customers/sync`

Endpoint auditoria del modulo: `GET /api/ar/audit?limit=100`

Request comisiones:

```json
{
  "method": "collected_amount",
  "rate": 0.1,
  "seller_id": "SELL-01",
  "collector_id": "COLL-01"
}
```

`method` soportado:

- `collected_amount`
- `fixed_per_receipt`
- `mixed`

## 18) Activos fijos y diferidos

Headers requeridos en endpoints `api/fa/*`:

- `X-User-Id: <user_id>`

Permisos requeridos:

- Proceso: `fa.<proceso>.<accion>` (ej. `fa.assets.write`, `fa.depreciation.write`).
- Empresa: `fa.company.<company_id>` o wildcard (`fa.company.*`).
- Sucursal: `fa.branch.<branch_id>` o wildcard (`fa.branch.*`).
- Tipo de documento (cuando aplica): `fa.document_type.<document_type>`.

Endpoint crear activo: `POST /api/fa/assets`

Request:

```json
{
  "company_id": "EMP-01",
  "branch_id": "SUC-01",
  "asset_code": "EQ-001",
  "name": "Laptop",
  "accounting_type": "equipment",
  "category": "it",
  "department": "TI",
  "responsible": "USR-01",
  "depreciation_method": "straight_line",
  "useful_life_months": 36,
  "purchase_amount": 1200,
  "residual_value": 100,
  "document_type": "asset_entry"
}
```

Endpoints principales:

- Crear activos por lote: `POST /api/fa/assets/batch`
- Depreciar activo: `POST /api/fa/assets/<asset_id>/depreciation`
- Revalorizar/mejorar activo: `POST /api/fa/assets/<asset_id>/revaluation`
- Trasladar activo: `POST /api/fa/assets/<asset_id>/transfer`
- Salida de activo a inventario para facturacion: `POST /api/fa/assets/<asset_id>/send-to-inventory`
- Inventario de activos: `GET /api/fa/assets/inventory?company_id=EMP-01&branch_id=SUC-01`
- Historico de movimientos: `GET /api/fa/assets/<asset_id>/movements`
- Diferidos/prepagados: `POST /api/fa/deferred-expenses`
- Carga/exportacion a Excel/CSV/PDF: `GET /api/fa/export/assets?format=excel`
- Auditoria del modulo: `GET /api/fa/audit?limit=100`

## 19) Facturacion

Headers requeridos en endpoints `api/billing/*`:

- `X-User-Id: <user_id>`

Permisos requeridos:

- Proceso: `billing.<proceso>.<accion>` (ej. `billing.documents.write`).
- Empresa: `billing.company.<company_id>` o wildcard (`billing.company.*`).
- Sucursal: `billing.branch.<branch_id>` o wildcard (`billing.branch.*`).
- Tipo de documento (cuando aplica): `billing.document_type.<document_type>`.

Endpoints principales:

- Listas de precio: `POST /api/billing/price-lists`
- Fidelizacion cliente: `POST /api/billing/customers/loyalty`
- Transportistas/ficha vehiculo: `POST /api/billing/carriers`
- Crear documento (cotizacion, pre-factura, conduce, POS, servicios): `POST /api/billing/documents`
- Impresion/reimpresion: `POST /api/billing/documents/<document_id>/print`
- Anulacion automatica: `POST /api/billing/documents/<document_id>/cancel`
- Envio eNCF a DGII: `POST /api/billing/documents/<document_id>/send-dgii`
- Anulacion eNCF no usados DGII: `POST /api/billing/dgii/encf/unused/cancel`
- Despacho de mercancia: `GET /api/billing/dispatch/report`
- Formato 607: `GET /api/billing/dgii/607?format=excel|csv|pdf|txt`
- Formato 608: `GET /api/billing/dgii/608?format=excel|csv|pdf|txt`
- Envio PDF por email: `POST /api/billing/documents/<document_id>/send-email`
- Auditoria del modulo: `GET /api/billing/audit?limit=100`

## 20) Inventario y suministro

Headers requeridos en endpoints `api/is/*`:

- `X-User-Id: <user_id>`

Permisos requeridos:

- Proceso: `is.<proceso>.<accion>` (ej. `is.movements.write`).
- Empresa: `is.company.<company_id>` o wildcard (`is.company.*`).
- Sucursal: `is.branch.<branch_id>` o wildcard (`is.branch.*`).
- Tipo de documento (cuando aplica): `is.document_type.<document_type>`.

Endpoints principales:

- Crear producto (inventario/suministro/servicio): `POST /api/is/products`
- Movimiento de inventario: `POST /api/is/movements`
- Transferencia entre almacenes: `POST /api/is/transfers`
- Devolucion de ventas con eNCF: `POST /api/is/returns`
- Entrada de produccion: `POST /api/is/production-entry`
- Reporte de existencia en DOP/USD: `GET /api/is/reports/stock?currency=DOP|USD`
- Reporte por producto/grupo/linea/sublinea/tipo contable: `GET /api/is/reports/by-dimension?dimension=product|group|line|subline|accounting_type`
- Conteo fisico (carga desde Excel integrada como filas): `POST /api/is/physical-counts`
- Historico de conteo fisico: `GET /api/is/physical-counts/history`
- Envio eNCF de compras E41: `POST /api/is/dgii/purchases/encf`
- Envio eNCF devolucion E34: `POST /api/is/dgii/returns/encf`
- Auditoria del modulo: `GET /api/is/audit?limit=100`

## 21) Cuentas por pagar - flujo rapido (proveedor -> documento -> pago -> DGII 606)

Headers requeridos en endpoints `api/ap/*`:

- `X-User-Id: <user_id>`

Permisos requeridos:

- Proceso: `ap.<proceso>.<accion>` (ej. `ap.documents.write`, `ap.payments.write`).
- Empresa: `ap.company.<company_id>` o wildcard (`ap.company.*`).
- Sucursal: `ap.branch.<branch_id>` o wildcard (`ap.branch.*`).
- Tipo de documento (cuando aplica): `ap.document_type.<document_type>`.

1. Crear proveedor

Endpoint: `POST /api/ap/suppliers`

Request:

```json
{
  "company_id": "EMP-01",
  "branch_id": "SUC-01",
  "name": "Proveedor Demo SRL",
  "accounting_type": "general",
  "currency": "DOP",
  "informal": false,
  "ncf_prefix": "B11"
}
```

2. Registrar documento de proveedor

Endpoint: `POST /api/ap/documents`

Request:

```json
{
  "supplier_id": "SUP-0001",
  "company_id": "EMP-01",
  "branch_id": "SUC-01",
  "document_type": "invoice",
  "amount": 15000,
  "currency": "DOP",
  "encf_code": "E410000000001"
}
```

3. Aplicar pago y generar solicitud a Bancos

Endpoint: `POST /api/ap/documents/<document_id>/payments`

Request:

```json
{
  "amount": 10000,
  "generate_bank_request": true
}
```

4. Descargar formato DGII 606

Endpoint: `GET /api/ap/dgii/606?company_id=EMP-01&branch_id=SUC-01&format=txt`

Notas:

- `format` soportado: `excel`, `csv`, `pdf`, `txt`.
- Para antiguedad de saldos: `GET /api/ap/aging?company_id=EMP-01&branch_id=SUC-01`.
- Para certificado de retencion: `GET /api/ap/documents/<document_id>/withholding-certificate`.

Ejemplo `curl` (PowerShell):

```powershell
$baseUrl = "http://127.0.0.1:5000"
$userId = "USR-AP-01"
$companyId = "EMP-01"
$branchId = "SUC-01"

# 1) Crear proveedor
$supplierBody = @{
  company_id = $companyId
  branch_id = $branchId
  name = "Proveedor Demo SRL"
  accounting_type = "general"
  currency = "DOP"
  informal = $false
  ncf_prefix = "B11"
} | ConvertTo-Json

$supplier = Invoke-RestMethod -Method Post `
  -Uri "$baseUrl/api/ap/suppliers" `
  -Headers @{ "X-User-Id" = $userId } `
  -ContentType "application/json" `
  -Body $supplierBody

$supplierId = $supplier.supplier_id

# 2) Crear documento
$documentBody = @{
  supplier_id = $supplierId
  company_id = $companyId
  branch_id = $branchId
  document_type = "invoice"
  amount = 15000
  currency = "DOP"
  encf_code = "E410000000001"
} | ConvertTo-Json

$document = Invoke-RestMethod -Method Post `
  -Uri "$baseUrl/api/ap/documents" `
  -Headers @{ "X-User-Id" = $userId } `
  -ContentType "application/json" `
  -Body $documentBody

$documentId = $document.document_id

# 3) Aplicar pago
$paymentBody = @{
  amount = 10000
  generate_bank_request = $true
} | ConvertTo-Json

Invoke-RestMethod -Method Post `
  -Uri "$baseUrl/api/ap/documents/$documentId/payments" `
  -Headers @{ "X-User-Id" = $userId } `
  -ContentType "application/json" `
  -Body $paymentBody

# 4) Descargar DGII 606 TXT
Invoke-WebRequest -Method Get `
  -Uri "$baseUrl/api/ap/dgii/606?company_id=$companyId&branch_id=$branchId&format=txt" `
  -Headers @{ "X-User-Id" = $userId } `
  -OutFile ".\\dgii_606.txt"
```

## Migraciones de nomina (DB)

No es endpoint HTTP. Es soporte de infraestructura:

1. SQLite:

```powershell
python -m syserp.hr.migrate_payroll --db sqlite --sqlite-path syserp_payroll.db
```

2. PostgreSQL (imprime SQL):

```powershell
python -m syserp.hr.migrate_payroll --db postgresql
```

3. MySQL (imprime SQL):

```powershell
python -m syserp.hr.migrate_payroll --db mysql
```

## Migraciones de cuentas por cobrar (DB)

No es endpoint HTTP. Es soporte de infraestructura:

1. SQLite:

```powershell
python -m syserp.ar.migrate_ar --db sqlite --sqlite-path syserp_ar.db
```

2. PostgreSQL (imprime SQL):

```powershell
python -m syserp.ar.migrate_ar --db postgresql
```

3. MySQL (imprime SQL):

```powershell
python -m syserp.ar.migrate_ar --db mysql
```

## Migraciones de cuentas por pagar (DB)

No es endpoint HTTP. Es soporte de infraestructura:

1. SQLite:

```powershell
python -m syserp.ap.migrate_ap --db sqlite --sqlite-path syserp_ap.db
```

2. PostgreSQL (imprime SQL):

```powershell
python -m syserp.ap.migrate_ap --db postgresql
```

3. MySQL (imprime SQL):

```powershell
python -m syserp.ap.migrate_ap --db mysql
```

## Migraciones de activos fijos y diferidos (DB)

No es endpoint HTTP. Es soporte de infraestructura:

1. SQLite:

```powershell
python -m syserp.fa.migrate_fa --db sqlite --sqlite-path syserp_fa.db
```

2. PostgreSQL (imprime SQL):

```powershell
python -m syserp.fa.migrate_fa --db postgresql
```

3. MySQL (imprime SQL):

```powershell
python -m syserp.fa.migrate_fa --db mysql
```

## Migraciones de facturacion (DB)

No es endpoint HTTP. Es soporte de infraestructura:

1. SQLite:

```powershell
python -m syserp.billing.migrate_billing --db sqlite --sqlite-path syserp_billing.db
```

2. PostgreSQL (imprime SQL):

```powershell
python -m syserp.billing.migrate_billing --db postgresql
```

3. MySQL (imprime SQL):

```powershell
python -m syserp.billing.migrate_billing --db mysql
```

## Migraciones de inventario y suministro (DB)

No es endpoint HTTP. Es soporte de infraestructura:

1. SQLite:

```powershell
python -m syserp.isupply.migrate_isupply --db sqlite --sqlite-path syserp_is.db
```

2. PostgreSQL (imprime SQL):

```powershell
python -m syserp.isupply.migrate_isupply --db postgresql
```

3. MySQL (imprime SQL):

```powershell
python -m syserp.isupply.migrate_isupply --db mysql
```

## Errores comunes

- Formato no soportado: `400`
- Dependencia faltante de PDF/Excel: `400` con mensaje de instalacion.
- Recibo no encontrado: `404`.
- Stock insuficiente en salida de inventario: `400`.

## Recomendaciones de integracion

1. Validar payload en frontend antes de enviar.
2. Guardar copia del archivo generado en almacenamiento corporativo.
3. Asociar `invoice_id` con auditoria y eventos de negocio.
