import { requestJson } from "./api.js";
import { formatJson, parseNumber } from "./utils.js";

export function initFiscalModule() {
  const fiscalForm = document.getElementById("fiscal-form");
  const fiscalOutput = document.getElementById("fiscal-output");

  fiscalForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    fiscalOutput.textContent = "Calculando...";
    const formData = new FormData(fiscalForm);
    const payload = {
      invoice_id: formData.get("invoice_id"),
      country_code: formData.get("country_code"),
      subtotal: parseNumber(formData.get("subtotal")),
    };
    try {
      const data = await requestJson("/api/fiscal/compute", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      fiscalOutput.textContent = formatJson(data);
    } catch (error) {
      fiscalOutput.textContent = `Error: ${error.message}`;
    }
  });
}
