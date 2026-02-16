import { requestJson } from "./api.js";
import { formatJson, parseNumber } from "./utils.js";

function parseCompanyBranch(formData) {
  return {
    company_id: String(formData.get("company_id") || "").trim().toUpperCase(),
    branch_id: String(formData.get("branch_id") || "").trim().toUpperCase(),
  };
}

export function initArModule() {
  const routeForm = document.getElementById("ar-route-form");
  const routeOutput = document.getElementById("ar-route-output");
  const documentForm = document.getElementById("ar-document-form");
  const documentOutput = document.getElementById("ar-document-output");
  const paymentForm = document.getElementById("ar-payment-form");
  const paymentOutput = document.getElementById("ar-payment-output");
  const checkForm = document.getElementById("ar-future-check-form");
  const checkOutput = document.getElementById("ar-future-check-output");
  const agingForm = document.getElementById("ar-aging-form");
  const agingOutput = document.getElementById("ar-aging-output");
  const commissionForm = document.getElementById("ar-commission-form");
  const commissionOutput = document.getElementById("ar-commission-output");

  if (!routeForm) {
    return;
  }

  routeForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    routeOutput.textContent = "Guardando ruta...";
    const formData = new FormData(routeForm);
    const payload = {
      ...parseCompanyBranch(formData),
      customer_id: String(formData.get("customer_id") || "").trim(),
      seller_id: String(formData.get("seller_id") || "").trim(),
      route_group: String(formData.get("route_group") || "").trim(),
      route_id: String(formData.get("route_id") || "").trim(),
      visit_day: String(formData.get("visit_day") || "").trim(),
      visit_order: Number(formData.get("visit_order") || 0),
      zone: String(formData.get("zone") || "").trim(),
      customer_type: String(formData.get("customer_type") || "").trim(),
    };
    try {
      const data = await requestJson("/api/ar/customers/route", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      routeOutput.textContent = formatJson(data);
    } catch (error) {
      routeOutput.textContent = `Error: ${error.message}`;
    }
  });

  documentForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    documentOutput.textContent = "Creando documento...";
    const formData = new FormData(documentForm);
    const payload = {
      ...parseCompanyBranch(formData),
      document_type: String(formData.get("document_type") || "").trim(),
      customer_id: String(formData.get("customer_id") || "").trim(),
      seller_id: String(formData.get("seller_id") || "").trim(),
      route_id: String(formData.get("route_id") || "").trim(),
      customer_type: String(formData.get("customer_type") || "").trim(),
      zone: String(formData.get("zone") || "").trim(),
      issue_date: String(formData.get("issue_date") || "").trim(),
      due_date: String(formData.get("due_date") || "").trim(),
      amount: parseNumber(formData.get("amount")),
      fiscal_code: String(formData.get("fiscal_code") || "").trim(),
      notes: String(formData.get("notes") || "").trim(),
    };
    try {
      const data = await requestJson("/api/ar/documents", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      documentOutput.textContent = formatJson(data);
    } catch (error) {
      documentOutput.textContent = `Error: ${error.message}`;
    }
  });

  paymentForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    paymentOutput.textContent = "Aplicando pago...";
    const formData = new FormData(paymentForm);
    const payload = {
      ...parseCompanyBranch(formData),
      document_id: String(formData.get("document_id") || "").trim(),
      amount: parseNumber(formData.get("amount")),
      payment_method: String(formData.get("payment_method") || "").trim(),
      collector_id: String(formData.get("collector_id") || "").trim(),
      bank_deposit: formData.get("bank_deposit") === "on",
    };
    try {
      const data = await requestJson("/api/ar/payments", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      paymentOutput.textContent = formatJson(data);
    } catch (error) {
      paymentOutput.textContent = `Error: ${error.message}`;
    }
  });

  checkForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    checkOutput.textContent = "Registrando cheque...";
    const formData = new FormData(checkForm);
    const payload = {
      ...parseCompanyBranch(formData),
      customer_id: String(formData.get("customer_id") || "").trim(),
      document_id: String(formData.get("document_id") || "").trim(),
      amount: parseNumber(formData.get("amount")),
      check_number: String(formData.get("check_number") || "").trim(),
      due_on: String(formData.get("due_on") || "").trim(),
    };
    try {
      const data = await requestJson("/api/ar/checks/future", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      checkOutput.textContent = formatJson(data);
    } catch (error) {
      checkOutput.textContent = `Error: ${error.message}`;
    }
  });

  agingForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    agingOutput.textContent = "Calculando antiguedad...";
    const formData = new FormData(agingForm);
    const params = new URLSearchParams({
      as_of: String(formData.get("as_of") || "").trim(),
      company_id: String(formData.get("company_id") || "").trim().toUpperCase(),
      branch_id: String(formData.get("branch_id") || "").trim().toUpperCase(),
    });
    try {
      const data = await requestJson(`/api/ar/aging?${params.toString()}`);
      agingOutput.textContent = formatJson(data);
    } catch (error) {
      agingOutput.textContent = `Error: ${error.message}`;
    }
  });

  commissionForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    commissionOutput.textContent = "Calculando comision...";
    const formData = new FormData(commissionForm);
    const payload = {
      ...parseCompanyBranch(formData),
      method: String(formData.get("method") || "").trim(),
      rate: parseNumber(formData.get("rate")),
      seller_id: String(formData.get("seller_id") || "").trim(),
      collector_id: String(formData.get("collector_id") || "").trim(),
    };
    try {
      const data = await requestJson("/api/ar/commissions/calculate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      commissionOutput.textContent = formatJson(data);
    } catch (error) {
      commissionOutput.textContent = `Error: ${error.message}`;
    }
  });
}
