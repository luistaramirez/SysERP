import { requestBlob, requestJson } from "./api.js";
import { downloadBlob, formatJson, parseNumber } from "./utils.js";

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

export function initBillingModule() {
  const priceListForm = document.getElementById("billing-price-list-form");
  const priceListOutput = document.getElementById("billing-price-list-output");
  const loyaltyForm = document.getElementById("billing-loyalty-form");
  const loyaltyOutput = document.getElementById("billing-loyalty-output");
  const carrierForm = document.getElementById("billing-carrier-form");
  const carrierOutput = document.getElementById("billing-carrier-output");
  const documentForm = document.getElementById("billing-document-form");
  const documentOutput = document.getElementById("billing-document-output");
  const printForm = document.getElementById("billing-print-form");
  const printOutput = document.getElementById("billing-print-output");
  const cancelForm = document.getElementById("billing-cancel-form");
  const cancelOutput = document.getElementById("billing-cancel-output");
  const dgiiSendForm = document.getElementById("billing-dgii-send-form");
  const dgiiSendOutput = document.getElementById("billing-dgii-send-output");
  const dgiiUnusedForm = document.getElementById("billing-dgii-unused-form");
  const dgiiUnusedOutput = document.getElementById("billing-dgii-unused-output");
  const emailForm = document.getElementById("billing-email-form");
  const emailOutput = document.getElementById("billing-email-output");
  const dispatchForm = document.getElementById("billing-dispatch-form");
  const dispatchOutput = document.getElementById("billing-dispatch-output");
  const dgii607Form = document.getElementById("billing-607-form");
  const dgii607Output = document.getElementById("billing-607-output");
  const dgii608Form = document.getElementById("billing-608-form");
  const dgii608Output = document.getElementById("billing-608-output");
  const auditForm = document.getElementById("billing-audit-form");
  const auditOutput = document.getElementById("billing-audit-output");

  if (!priceListForm) {
    return;
  }

  priceListForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    priceListOutput.textContent = "Guardando lista de precios...";
    const formData = new FormData(priceListForm);
    try {
      const payload = {
        ...parseCompanyBranch(formData),
        name: String(formData.get("name") || "").trim(),
        currency: String(formData.get("currency") || "").trim(),
        active: formData.get("active") === "on",
        items: parseJsonArray(formData.get("items_json"), "items_json"),
      };
      const data = await requestJson("/api/billing/price-lists", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      priceListOutput.textContent = formatJson(data);
    } catch (error) {
      priceListOutput.textContent = `Error: ${error.message}`;
    }
  });

  loyaltyForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    loyaltyOutput.textContent = "Actualizando fidelizacion...";
    const formData = new FormData(loyaltyForm);
    const payload = {
      ...parseCompanyBranch(formData),
      customer_id: String(formData.get("customer_id") || "").trim(),
      points: parseNumber(formData.get("points")),
    };
    try {
      const data = await requestJson("/api/billing/customers/loyalty", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      loyaltyOutput.textContent = formatJson(data);
    } catch (error) {
      loyaltyOutput.textContent = `Error: ${error.message}`;
    }
  });

  carrierForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    carrierOutput.textContent = "Registrando transportista...";
    const formData = new FormData(carrierForm);
    const payload = {
      ...parseCompanyBranch(formData),
      name: String(formData.get("name") || "").trim(),
      vehicle_plate: String(formData.get("vehicle_plate") || "").trim(),
      vehicle_type: String(formData.get("vehicle_type") || "").trim(),
    };
    try {
      const data = await requestJson("/api/billing/carriers", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      carrierOutput.textContent = formatJson(data);
    } catch (error) {
      carrierOutput.textContent = `Error: ${error.message}`;
    }
  });

  documentForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    documentOutput.textContent = "Creando documento de facturacion...";
    const formData = new FormData(documentForm);
    try {
      const payload = {
        ...parseCompanyBranch(formData),
        document_type: String(formData.get("document_type") || "").trim(),
        customer_id: String(formData.get("customer_id") || "").trim(),
        seller_id: String(formData.get("seller_id") || "").trim(),
        currency: String(formData.get("currency") || "").trim(),
        exchange_rate: parseNumber(formData.get("exchange_rate")),
        installment_count: Number(formData.get("installment_count") || 1),
        ncf_type: String(formData.get("ncf_type") || "").trim(),
        route_group: String(formData.get("route_group") || "").trim(),
        route_id: String(formData.get("route_id") || "").trim(),
        zone: String(formData.get("zone") || "").trim(),
        customer_type: String(formData.get("customer_type") || "").trim(),
        encf_code: String(formData.get("encf_code") || "").trim(),
        lines: parseJsonArray(formData.get("lines_json"), "lines_json"),
      };
      const data = await requestJson("/api/billing/documents", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      documentOutput.textContent = formatJson(data);
    } catch (error) {
      documentOutput.textContent = `Error: ${error.message}`;
    }
  });

  printForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    printOutput.textContent = "Procesando impresion...";
    const formData = new FormData(printForm);
    const documentId = String(formData.get("document_id") || "").trim();
    const payload = {
      ...parseCompanyBranch(formData),
      reprint: formData.get("reprint") === "on",
    };
    try {
      const data = await requestJson(`/api/billing/documents/${encodeURIComponent(documentId)}/print`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      printOutput.textContent = formatJson(data);
    } catch (error) {
      printOutput.textContent = `Error: ${error.message}`;
    }
  });

  cancelForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    cancelOutput.textContent = "Anulando documento...";
    const formData = new FormData(cancelForm);
    const documentId = String(formData.get("document_id") || "").trim();
    const payload = {
      ...parseCompanyBranch(formData),
      reason: String(formData.get("reason") || "").trim(),
    };
    try {
      const data = await requestJson(`/api/billing/documents/${encodeURIComponent(documentId)}/cancel`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      cancelOutput.textContent = formatJson(data);
    } catch (error) {
      cancelOutput.textContent = `Error: ${error.message}`;
    }
  });

  dgiiSendForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    dgiiSendOutput.textContent = "Enviando eNCF a DGII...";
    const formData = new FormData(dgiiSendForm);
    const documentId = String(formData.get("document_id") || "").trim();
    const payload = parseCompanyBranch(formData);
    try {
      const data = await requestJson(`/api/billing/documents/${encodeURIComponent(documentId)}/send-dgii`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      dgiiSendOutput.textContent = formatJson(data);
    } catch (error) {
      dgiiSendOutput.textContent = `Error: ${error.message}`;
    }
  });

  dgiiUnusedForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    dgiiUnusedOutput.textContent = "Enviando anulacion de eNCF no usados...";
    const formData = new FormData(dgiiUnusedForm);
    try {
      const payload = {
        ...parseCompanyBranch(formData),
        encf_codes: String(formData.get("encf_codes") || "")
          .split(",")
          .map((value) => value.trim())
          .filter(Boolean),
      };
      const data = await requestJson("/api/billing/dgii/encf/unused/cancel", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      dgiiUnusedOutput.textContent = formatJson(data);
    } catch (error) {
      dgiiUnusedOutput.textContent = `Error: ${error.message}`;
    }
  });

  emailForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    emailOutput.textContent = "Enviando PDF por email...";
    const formData = new FormData(emailForm);
    const documentId = String(formData.get("document_id") || "").trim();
    const payload = {
      ...parseCompanyBranch(formData),
      recipient_email: String(formData.get("recipient_email") || "").trim(),
    };
    try {
      const data = await requestJson(`/api/billing/documents/${encodeURIComponent(documentId)}/send-email`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      emailOutput.textContent = formatJson(data);
    } catch (error) {
      emailOutput.textContent = `Error: ${error.message}`;
    }
  });

  dispatchForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    dispatchOutput.textContent = "Consultando despacho...";
    const formData = new FormData(dispatchForm);
    const params = new URLSearchParams(parseCompanyBranch(formData));
    try {
      const data = await requestJson(`/api/billing/dispatch/report?${params.toString()}`);
      dispatchOutput.textContent = formatJson(data);
    } catch (error) {
      dispatchOutput.textContent = `Error: ${error.message}`;
    }
  });

  dgii607Form.addEventListener("submit", async (event) => {
    event.preventDefault();
    dgii607Output.textContent = "Generando 607...";
    const formData = new FormData(dgii607Form);
    const format = String(formData.get("format") || "excel").trim();
    const params = new URLSearchParams({
      ...parseCompanyBranch(formData),
      format,
    });
    try {
      const fallback = `dgii_607.${format === "xlsx" ? "xlsx" : format}`;
      const { blob, fileName } = await requestBlob(
        `/api/billing/dgii/607?${params.toString()}`,
        { method: "GET" },
        fallback
      );
      downloadBlob(blob, fileName);
      dgii607Output.textContent = formatJson({ ok: true, file_name: fileName, size_bytes: blob.size });
    } catch (error) {
      dgii607Output.textContent = `Error: ${error.message}`;
    }
  });

  dgii608Form.addEventListener("submit", async (event) => {
    event.preventDefault();
    dgii608Output.textContent = "Generando 608...";
    const formData = new FormData(dgii608Form);
    const format = String(formData.get("format") || "excel").trim();
    const params = new URLSearchParams({
      ...parseCompanyBranch(formData),
      format,
    });
    try {
      const fallback = `dgii_608.${format === "xlsx" ? "xlsx" : format}`;
      const { blob, fileName } = await requestBlob(
        `/api/billing/dgii/608?${params.toString()}`,
        { method: "GET" },
        fallback
      );
      downloadBlob(blob, fileName);
      dgii608Output.textContent = formatJson({ ok: true, file_name: fileName, size_bytes: blob.size });
    } catch (error) {
      dgii608Output.textContent = `Error: ${error.message}`;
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
      const data = await requestJson(`/api/billing/audit?${params.toString()}`);
      auditOutput.textContent = formatJson(data);
    } catch (error) {
      auditOutput.textContent = `Error: ${error.message}`;
    }
  });
}
