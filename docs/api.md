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

## Errores comunes

- Formato no soportado: `400`
- Dependencia faltante de PDF/Excel: `400` con mensaje de instalacion.
- Recibo no encontrado: `404`.
- Stock insuficiente en salida de inventario: `400`.

## Recomendaciones de integracion

1. Validar payload en frontend antes de enviar.
2. Guardar copia del archivo generado en almacenamiento corporativo.
3. Asociar `invoice_id` con auditoria y eventos de negocio.
