import { requestBlob, requestJson } from "./api.js";
import { downloadBlob, formatJson, parseNumber } from "./utils.js";

function parseCompanyBranch(formData) {
  return {
    company_id: String(formData.get("company_id") || "").trim().toUpperCase(),
    branch_id: String(formData.get("branch_id") || "").trim().toUpperCase(),
  };
}

function parseBatchItems(raw) {
  const text = String(raw || "").trim();
  if (!text) {
    return [];
  }
  const parsed = JSON.parse(text);
  if (!Array.isArray(parsed)) {
    throw new Error("items_json debe ser un arreglo JSON");
  }
  return parsed;
}

export function initFaModule() {
  const assetForm = document.getElementById("fa-asset-form");
  const assetOutput = document.getElementById("fa-asset-output");
  const batchForm = document.getElementById("fa-batch-form");
  const batchOutput = document.getElementById("fa-batch-output");
  const depreciationForm = document.getElementById("fa-depreciation-form");
  const depreciationOutput = document.getElementById("fa-depreciation-output");
  const revaluationForm = document.getElementById("fa-revaluation-form");
  const revaluationOutput = document.getElementById("fa-revaluation-output");
  const transferForm = document.getElementById("fa-transfer-form");
  const transferOutput = document.getElementById("fa-transfer-output");
  const inventoryOutputForm = document.getElementById("fa-inventory-output-form");
  const inventoryOutputResult = document.getElementById("fa-inventory-output-result");
  const deferredForm = document.getElementById("fa-deferred-form");
  const deferredOutput = document.getElementById("fa-deferred-output");
  const inventoryForm = document.getElementById("fa-inventory-form");
  const inventoryOutput = document.getElementById("fa-inventory-output");
  const movementsForm = document.getElementById("fa-movements-form");
  const movementsOutput = document.getElementById("fa-movements-output");
  const exportForm = document.getElementById("fa-export-form");
  const exportOutput = document.getElementById("fa-export-output");
  const auditForm = document.getElementById("fa-audit-form");
  const auditOutput = document.getElementById("fa-audit-output");

  if (!assetForm) {
    return;
  }

  assetForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    assetOutput.textContent = "Creando activo...";
    const formData = new FormData(assetForm);
    const payload = {
      ...parseCompanyBranch(formData),
      asset_code: String(formData.get("asset_code") || "").trim(),
      name: String(formData.get("name") || "").trim(),
      accounting_type: String(formData.get("accounting_type") || "").trim(),
      category: String(formData.get("category") || "").trim(),
      department: String(formData.get("department") || "").trim(),
      responsible: String(formData.get("responsible") || "").trim(),
      depreciation_method: String(formData.get("depreciation_method") || "").trim(),
      useful_life_months: Number(formData.get("useful_life_months") || 0),
      purchase_amount: parseNumber(formData.get("purchase_amount")),
      residual_value: parseNumber(formData.get("residual_value")) || 0,
      document_type: String(formData.get("document_type") || "asset_entry").trim(),
      status: String(formData.get("status") || "active").trim(),
    };
    try {
      const data = await requestJson("/api/fa/assets", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      assetOutput.textContent = formatJson(data);
    } catch (error) {
      assetOutput.textContent = `Error: ${error.message}`;
    }
  });

  batchForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    batchOutput.textContent = "Creando activos por lote...";
    const formData = new FormData(batchForm);
    try {
      const payload = {
        ...parseCompanyBranch(formData),
        document_type: String(formData.get("document_type") || "asset_entry").trim(),
        items: parseBatchItems(formData.get("items_json")),
      };
      const data = await requestJson("/api/fa/assets/batch", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      batchOutput.textContent = formatJson(data);
    } catch (error) {
      batchOutput.textContent = `Error: ${error.message}`;
    }
  });

  depreciationForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    depreciationOutput.textContent = "Registrando depreciacion...";
    const formData = new FormData(depreciationForm);
    const assetId = String(formData.get("asset_id") || "").trim();
    const payload = {
      ...parseCompanyBranch(formData),
      amount: parseNumber(formData.get("amount")),
      reason: String(formData.get("reason") || "").trim(),
    };
    try {
      const data = await requestJson(`/api/fa/assets/${encodeURIComponent(assetId)}/depreciation`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      depreciationOutput.textContent = formatJson(data);
    } catch (error) {
      depreciationOutput.textContent = `Error: ${error.message}`;
    }
  });

  revaluationForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    revaluationOutput.textContent = "Registrando revalorizacion...";
    const formData = new FormData(revaluationForm);
    const assetId = String(formData.get("asset_id") || "").trim();
    const payload = {
      ...parseCompanyBranch(formData),
      amount: parseNumber(formData.get("amount")),
      reason: String(formData.get("reason") || "").trim(),
    };
    try {
      const data = await requestJson(`/api/fa/assets/${encodeURIComponent(assetId)}/revaluation`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      revaluationOutput.textContent = formatJson(data);
    } catch (error) {
      revaluationOutput.textContent = `Error: ${error.message}`;
    }
  });

  transferForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    transferOutput.textContent = "Trasladando activo...";
    const formData = new FormData(transferForm);
    const assetId = String(formData.get("asset_id") || "").trim();
    const payload = {
      ...parseCompanyBranch(formData),
      department: String(formData.get("department") || "").trim(),
      responsible: String(formData.get("responsible") || "").trim(),
      reason: String(formData.get("reason") || "").trim(),
    };
    try {
      const data = await requestJson(`/api/fa/assets/${encodeURIComponent(assetId)}/transfer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      transferOutput.textContent = formatJson(data);
    } catch (error) {
      transferOutput.textContent = `Error: ${error.message}`;
    }
  });

  inventoryOutputForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    inventoryOutputResult.textContent = "Enviando activo a inventario...";
    const formData = new FormData(inventoryOutputForm);
    const assetId = String(formData.get("asset_id") || "").trim();
    const payload = {
      ...parseCompanyBranch(formData),
      reason: String(formData.get("reason") || "").trim(),
    };
    try {
      const data = await requestJson(
        `/api/fa/assets/${encodeURIComponent(assetId)}/send-to-inventory`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        }
      );
      inventoryOutputResult.textContent = formatJson(data);
    } catch (error) {
      inventoryOutputResult.textContent = `Error: ${error.message}`;
    }
  });

  deferredForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    deferredOutput.textContent = "Registrando diferido...";
    const formData = new FormData(deferredForm);
    const payload = {
      ...parseCompanyBranch(formData),
      expense_code: String(formData.get("expense_code") || "").trim(),
      description: String(formData.get("description") || "").trim(),
      total_amount: parseNumber(formData.get("total_amount")),
      start_date: String(formData.get("start_date") || "").trim(),
      months: Number(formData.get("months") || 0),
      document_type: String(formData.get("document_type") || "deferred_entry").trim(),
    };
    try {
      const data = await requestJson("/api/fa/deferred-expenses", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      deferredOutput.textContent = formatJson(data);
    } catch (error) {
      deferredOutput.textContent = `Error: ${error.message}`;
    }
  });

  inventoryForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    inventoryOutput.textContent = "Consultando inventario de activos...";
    const formData = new FormData(inventoryForm);
    const params = new URLSearchParams(parseCompanyBranch(formData));
    try {
      const data = await requestJson(`/api/fa/assets/inventory?${params.toString()}`);
      inventoryOutput.textContent = formatJson(data);
    } catch (error) {
      inventoryOutput.textContent = `Error: ${error.message}`;
    }
  });

  movementsForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    movementsOutput.textContent = "Consultando historico...";
    const formData = new FormData(movementsForm);
    const assetId = String(formData.get("asset_id") || "").trim();
    const params = new URLSearchParams(parseCompanyBranch(formData));
    try {
      const data = await requestJson(
        `/api/fa/assets/${encodeURIComponent(assetId)}/movements?${params.toString()}`
      );
      movementsOutput.textContent = formatJson(data);
    } catch (error) {
      movementsOutput.textContent = `Error: ${error.message}`;
    }
  });

  exportForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    exportOutput.textContent = "Exportando activos...";
    const formData = new FormData(exportForm);
    const format = String(formData.get("format") || "excel").trim();
    const params = new URLSearchParams({
      ...parseCompanyBranch(formData),
      format,
    });
    try {
      const fallback = `fixed_assets.${format === "xlsx" ? "xlsx" : format}`;
      const { blob, fileName } = await requestBlob(
        `/api/fa/export/assets?${params.toString()}`,
        { method: "GET" },
        fallback
      );
      downloadBlob(blob, fileName);
      exportOutput.textContent = formatJson({ ok: true, file_name: fileName, size_bytes: blob.size });
    } catch (error) {
      exportOutput.textContent = `Error: ${error.message}`;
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
      const data = await requestJson(`/api/fa/audit?${params.toString()}`);
      auditOutput.textContent = formatJson(data);
    } catch (error) {
      auditOutput.textContent = `Error: ${error.message}`;
    }
  });
}
