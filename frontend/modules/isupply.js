import { requestJson } from "./api.js";
import { formatJson, parseNumber } from "./utils.js";

function parseCompanyBranch(formData) {
  return {
    company_id: String(formData.get("company_id") || "").trim().toUpperCase(),
    branch_id: String(formData.get("branch_id") || "").trim().toUpperCase(),
  };
}

function parseJsonArray(raw, fieldName) {
  const text = String(raw || "").trim();
  if (!text) {
    return [];
  }
  const parsed = JSON.parse(text);
  if (!Array.isArray(parsed)) {
    throw new Error(`${fieldName} debe ser un arreglo JSON`);
  }
  return parsed;
}

export function initIsupplyModule() {
  const productForm = document.getElementById("is-product-form");
  const productOutput = document.getElementById("is-product-output");
  const movementForm = document.getElementById("is-movement-form");
  const movementOutput = document.getElementById("is-movement-output");
  const transferForm = document.getElementById("is-transfer-form");
  const transferOutput = document.getElementById("is-transfer-output");
  const returnForm = document.getElementById("is-return-form");
  const returnOutput = document.getElementById("is-return-output");
  const productionForm = document.getElementById("is-production-form");
  const productionOutput = document.getElementById("is-production-output");
  const stockForm = document.getElementById("is-stock-form");
  const stockOutput = document.getElementById("is-stock-output");
  const dimensionForm = document.getElementById("is-dimension-form");
  const dimensionOutput = document.getElementById("is-dimension-output");
  const physicalForm = document.getElementById("is-physical-form");
  const physicalOutput = document.getElementById("is-physical-output");
  const physicalHistoryForm = document.getElementById("is-physical-history-form");
  const physicalHistoryOutput = document.getElementById("is-physical-history-output");
  const dgiiPurchaseForm = document.getElementById("is-dgii-purchase-form");
  const dgiiPurchaseOutput = document.getElementById("is-dgii-purchase-output");
  const dgiiReturnForm = document.getElementById("is-dgii-return-form");
  const dgiiReturnOutput = document.getElementById("is-dgii-return-output");
  const auditForm = document.getElementById("is-audit-form");
  const auditOutput = document.getElementById("is-audit-output");

  if (!productForm) {
    return;
  }

  productForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    productOutput.textContent = "Creando producto...";
    const formData = new FormData(productForm);
    try {
      const payload = {
        ...parseCompanyBranch(formData),
        document_type: String(formData.get("document_type") || "inbound").trim(),
        sku: String(formData.get("sku") || "").trim(),
        name: String(formData.get("name") || "").trim(),
        product_type: String(formData.get("product_type") || "").trim(),
        accounting_type: String(formData.get("accounting_type") || "").trim(),
        product_group: String(formData.get("product_group") || "").trim(),
        line: String(formData.get("line") || "").trim(),
        subline: String(formData.get("subline") || "").trim(),
        serial_tracking: formData.get("serial_tracking") === "on",
        packages: parseJsonArray(formData.get("packages_json"), "packages_json"),
        combo_items: parseJsonArray(formData.get("combo_items_json"), "combo_items_json"),
      };
      const data = await requestJson("/api/is/products", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      productOutput.textContent = formatJson(data);
    } catch (error) {
      productOutput.textContent = `Error: ${error.message}`;
    }
  });

  movementForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    movementOutput.textContent = "Registrando movimiento...";
    const formData = new FormData(movementForm);
    const payload = {
      ...parseCompanyBranch(formData),
      product_id: String(formData.get("product_id") || "").trim(),
      warehouse_id: String(formData.get("warehouse_id") || "").trim(),
      movement_type: String(formData.get("movement_type") || "").trim(),
      quantity: parseNumber(formData.get("quantity")),
      document_type: String(formData.get("document_type") || "").trim(),
      unit_cost: parseNumber(formData.get("unit_cost")),
      currency: String(formData.get("currency") || "").trim(),
      serial_number: String(formData.get("serial_number") || "").trim(),
      reference_document_id: String(formData.get("reference_document_id") || "").trim(),
      reference_encf: String(formData.get("reference_encf") || "").trim(),
    };
    try {
      const data = await requestJson("/api/is/movements", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      movementOutput.textContent = formatJson(data);
    } catch (error) {
      movementOutput.textContent = `Error: ${error.message}`;
    }
  });

  transferForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    transferOutput.textContent = "Aplicando transferencia...";
    const formData = new FormData(transferForm);
    const payload = {
      ...parseCompanyBranch(formData),
      product_id: String(formData.get("product_id") || "").trim(),
      from_warehouse: String(formData.get("from_warehouse") || "").trim(),
      to_warehouse: String(formData.get("to_warehouse") || "").trim(),
      quantity: parseNumber(formData.get("quantity")),
      unit_cost: parseNumber(formData.get("unit_cost")),
      serial_number: String(formData.get("serial_number") || "").trim(),
    };
    try {
      const data = await requestJson("/api/is/transfers", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      transferOutput.textContent = formatJson(data);
    } catch (error) {
      transferOutput.textContent = `Error: ${error.message}`;
    }
  });

  returnForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    returnOutput.textContent = "Registrando devolucion...";
    const formData = new FormData(returnForm);
    const payload = {
      ...parseCompanyBranch(formData),
      product_id: String(formData.get("product_id") || "").trim(),
      warehouse_id: String(formData.get("warehouse_id") || "").trim(),
      quantity: parseNumber(formData.get("quantity")),
      unit_cost: parseNumber(formData.get("unit_cost")),
      reference_document_id: String(formData.get("reference_document_id") || "").trim(),
      reference_encf: String(formData.get("reference_encf") || "").trim(),
      serial_number: String(formData.get("serial_number") || "").trim(),
    };
    try {
      const data = await requestJson("/api/is/returns", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      returnOutput.textContent = formatJson(data);
    } catch (error) {
      returnOutput.textContent = `Error: ${error.message}`;
    }
  });

  productionForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    productionOutput.textContent = "Registrando entrada de produccion...";
    const formData = new FormData(productionForm);
    const payload = {
      ...parseCompanyBranch(formData),
      product_id: String(formData.get("product_id") || "").trim(),
      warehouse_id: String(formData.get("warehouse_id") || "").trim(),
      quantity: parseNumber(formData.get("quantity")),
      unit_cost: parseNumber(formData.get("unit_cost")),
      serial_number: String(formData.get("serial_number") || "").trim(),
    };
    try {
      const data = await requestJson("/api/is/production-entry", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      productionOutput.textContent = formatJson(data);
    } catch (error) {
      productionOutput.textContent = `Error: ${error.message}`;
    }
  });

  stockForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    stockOutput.textContent = "Consultando existencia...";
    const formData = new FormData(stockForm);
    const params = new URLSearchParams({
      ...parseCompanyBranch(formData),
      currency: String(formData.get("currency") || "DOP").trim().toUpperCase(),
      usd_rate: String(formData.get("usd_rate") || "58"),
    });
    try {
      const data = await requestJson(`/api/is/reports/stock?${params.toString()}`);
      stockOutput.textContent = formatJson(data);
    } catch (error) {
      stockOutput.textContent = `Error: ${error.message}`;
    }
  });

  dimensionForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    dimensionOutput.textContent = "Generando reporte dimensional...";
    const formData = new FormData(dimensionForm);
    const params = new URLSearchParams({
      ...parseCompanyBranch(formData),
      dimension: String(formData.get("dimension") || "product").trim(),
    });
    try {
      const data = await requestJson(`/api/is/reports/by-dimension?${params.toString()}`);
      dimensionOutput.textContent = formatJson(data);
    } catch (error) {
      dimensionOutput.textContent = `Error: ${error.message}`;
    }
  });

  physicalForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    physicalOutput.textContent = "Cargando conteo fisico...";
    const formData = new FormData(physicalForm);
    try {
      const payload = {
        ...parseCompanyBranch(formData),
        warehouse_id: String(formData.get("warehouse_id") || "").trim(),
        rows: parseJsonArray(formData.get("rows_json"), "rows_json"),
      };
      const data = await requestJson("/api/is/physical-counts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      physicalOutput.textContent = formatJson(data);
    } catch (error) {
      physicalOutput.textContent = `Error: ${error.message}`;
    }
  });

  physicalHistoryForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    physicalHistoryOutput.textContent = "Consultando historico...";
    const formData = new FormData(physicalHistoryForm);
    const params = new URLSearchParams(parseCompanyBranch(formData));
    try {
      const data = await requestJson(`/api/is/physical-counts/history?${params.toString()}`);
      physicalHistoryOutput.textContent = formatJson(data);
    } catch (error) {
      physicalHistoryOutput.textContent = `Error: ${error.message}`;
    }
  });

  dgiiPurchaseForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    dgiiPurchaseOutput.textContent = "Enviando eNCF compras E41...";
    const formData = new FormData(dgiiPurchaseForm);
    const payload = {
      ...parseCompanyBranch(formData),
      reference_document_id: String(formData.get("reference_document_id") || "").trim(),
      encf_code: String(formData.get("encf_code") || "").trim(),
    };
    try {
      const data = await requestJson("/api/is/dgii/purchases/encf", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      dgiiPurchaseOutput.textContent = formatJson(data);
    } catch (error) {
      dgiiPurchaseOutput.textContent = `Error: ${error.message}`;
    }
  });

  dgiiReturnForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    dgiiReturnOutput.textContent = "Enviando eNCF devolucion E34...";
    const formData = new FormData(dgiiReturnForm);
    const payload = {
      ...parseCompanyBranch(formData),
      reference_document_id: String(formData.get("reference_document_id") || "").trim(),
      encf_code: String(formData.get("encf_code") || "").trim(),
    };
    try {
      const data = await requestJson("/api/is/dgii/returns/encf", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      dgiiReturnOutput.textContent = formatJson(data);
    } catch (error) {
      dgiiReturnOutput.textContent = `Error: ${error.message}`;
    }
  });

  auditForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    auditOutput.textContent = "Consultando auditoria...";
    const formData = new FormData(auditForm);
    const params = new URLSearchParams({
      ...parseCompanyBranch(formData),
      limit: String(formData.get("limit") || "20"),
    });
    try {
      const data = await requestJson(`/api/is/audit?${params.toString()}`);
      auditOutput.textContent = formatJson(data);
    } catch (error) {
      auditOutput.textContent = `Error: ${error.message}`;
    }
  });
}
