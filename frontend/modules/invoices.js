import { requestBlob } from "./api.js";
import { downloadBlob, formatJson, parseNumber } from "./utils.js";

export function initInvoicesModule() {
  const invoiceForm = document.getElementById("invoice-form");
  const invoiceOutput = document.getElementById("invoice-output");

  invoiceForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    invoiceOutput.textContent = "Generando...";
    const formData = new FormData(invoiceForm);
    const issueDate = String(formData.get("issue_date") || "").trim();
    const countryCode = String(formData.get("country_code") || "DO").trim();

    const payload = {
      format: String(formData.get("format") || "pdf").trim(),
      logo_path: String(formData.get("logo_path") || "").trim(),
      invoice: {
        invoice_id: String(formData.get("invoice_id") || "").trim(),
        customer_id: String(formData.get("customer_id") || "").trim(),
        country_code: countryCode,
        issuer: {
          name: String(formData.get("issuer_name") || "").trim(),
          tax_id: String(formData.get("issuer_tax_id") || "").trim(),
          address: "",
          country_code: countryCode,
        },
        customer: {
          name: String(formData.get("customer_name") || "").trim(),
          tax_id: String(formData.get("customer_tax_id") || "").trim(),
          address: "",
          country_code: countryCode,
        },
        fiscal: {
          document_type: String(formData.get("document_type") || "e-CF").trim(),
          fiscal_sequence: String(formData.get("fiscal_sequence") || "").trim(),
          payment_terms: String(formData.get("payment_terms") || "Contado").trim(),
        },
        lines: [
          {
            sku: String(formData.get("line_sku") || "").trim(),
            description: String(formData.get("line_description") || "").trim(),
            quantity: parseNumber(formData.get("line_quantity")),
            unit_price: {
              amount: parseNumber(formData.get("line_amount")),
              currency: String(formData.get("line_currency") || "DOP").trim(),
            },
          },
        ],
      },
    };

    if (issueDate) {
      payload.invoice.fiscal.issue_date = issueDate;
    }
    if (!payload.logo_path) {
      delete payload.logo_path;
    }

    try {
      const extension = payload.format === "txt" ? "txt" : "pdf";
      const { blob, fileName } = await requestBlob(
        "/api/invoices/print",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        },
        `${payload.invoice.invoice_id}.${extension}`
      );
      downloadBlob(blob, fileName);
      invoiceOutput.textContent = formatJson({
        ok: true,
        file_name: fileName,
        size_bytes: blob.size,
      });
    } catch (error) {
      invoiceOutput.textContent = `Error: ${error.message}`;
    }
  });
}
