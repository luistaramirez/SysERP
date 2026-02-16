import { state } from "./state.js";
import { requestJson } from "./api.js";
import { formatJson } from "./utils.js";

export function initCoreModule() {
  const apiConfigForm = document.getElementById("api-config-form");
  const apiBaseInput = document.getElementById("api-base-url");
  const apiConfigStatus = document.getElementById("api-config-status");
  const healthBtn = document.getElementById("health-btn");
  const healthOutput = document.getElementById("health-output");

  apiConfigForm.addEventListener("submit", (event) => {
    event.preventDefault();
    state.baseUrl = apiBaseInput.value.trim().replace(/\/$/, "");
    apiConfigStatus.textContent = `API configurada en: ${state.baseUrl}`;
  });

  healthBtn.addEventListener("click", async () => {
    healthOutput.textContent = "Consultando...";
    try {
      const data = await requestJson("/health");
      healthOutput.textContent = formatJson(data);
    } catch (error) {
      healthOutput.textContent = `Error: ${error.message}`;
    }
  });

  apiConfigStatus.textContent = `API configurada en: ${state.baseUrl}`;
}
