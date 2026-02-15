const state = {
  baseUrl: "http://127.0.0.1:5000",
};

const apiConfigForm = document.getElementById("api-config-form");
const apiBaseInput = document.getElementById("api-base-url");
const apiConfigStatus = document.getElementById("api-config-status");
const healthBtn = document.getElementById("health-btn");
const healthOutput = document.getElementById("health-output");
const fiscalForm = document.getElementById("fiscal-form");
const fiscalOutput = document.getElementById("fiscal-output");
const payrollForm = document.getElementById("payroll-form");
const payrollOutput = document.getElementById("payroll-output");
const historyForm = document.getElementById("history-form");
const historyOutput = document.getElementById("history-output");
const inventoryMoveForm = document.getElementById("inventory-move-form");
const inventoryMoveOutput = document.getElementById("inventory-move-output");
const inventorySnapshotForm = document.getElementById("inventory-snapshot-form");
const inventorySnapshotOutput = document.getElementById("inventory-snapshot-output");
const taxLines = document.getElementById("tax-lines");
const withholdingLines = document.getElementById("withholding-lines");
const bonusLines = document.getElementById("bonus-lines");

function formatJson(data) {
  return JSON.stringify(data, null, 2);
}

function parseNumber(value) {
  if (value === "" || value === null || value === undefined) {
    return null;
  }
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

function api(path) {
  return `${state.baseUrl}${path}`;
}

async function requestJson(path, options = {}) {
  const response = await fetch(api(path), options);
  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json")
    ? await response.json()
    : await response.text();
  if (!response.ok) {
    throw new Error(typeof payload === "string" ? payload : formatJson(payload));
  }
  return payload;
}

function createLineItem(kind, defaults = {}) {
  const item = document.createElement("div");
  item.className = "line-item";
  item.dataset.kind = kind;

  const nameInput = document.createElement("input");
  nameInput.type = "text";
  nameInput.placeholder = "Nombre";
  nameInput.value = defaults.name || "";
  nameInput.dataset.role = "name";

  const valueInput = document.createElement("input");
  valueInput.type = "number";
  valueInput.min = "0";
  valueInput.step = kind === "bonus" ? "0.01" : "0.001";
  valueInput.placeholder = kind === "bonus" ? "Monto" : "Tasa";
  valueInput.value = defaults.value || "";
  valueInput.dataset.role = "value";

  const removeBtn = document.createElement("button");
  removeBtn.type = "button";
  removeBtn.textContent = "Eliminar";
  removeBtn.addEventListener("click", () => item.remove());

  item.append(nameInput, valueInput, removeBtn);
  return item;
}

function addLine(kind, defaults = {}) {
  const item = createLineItem(kind, defaults);
  if (kind === "tax") {
    taxLines.appendChild(item);
  } else if (kind === "withholding") {
    withholdingLines.appendChild(item);
  } else {
    bonusLines.appendChild(item);
  }
}

function collectRateLines(container) {
  return [...container.querySelectorAll(".line-item")]
    .map((item) => {
      const name = item.querySelector("[data-role='name']").value.trim();
      const value = parseNumber(item.querySelector("[data-role='value']").value);
      if (!name || value === null) {
        return null;
      }
      return { name, rate: value };
    })
    .filter(Boolean);
}

function collectBonusLines(container) {
  return [...container.querySelectorAll(".line-item")]
    .map((item) => {
      const name = item.querySelector("[data-role='name']").value.trim();
      const value = parseNumber(item.querySelector("[data-role='value']").value);
      if (!name || value === null) {
        return null;
      }
      return { name, amount: value };
    })
    .filter(Boolean);
}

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

payrollForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  payrollOutput.textContent = "Calculando...";
  const formData = new FormData(payrollForm);
  const periodicity = formData.get("periodicity");
  const workedHours = parseNumber(formData.get("worked_hours"));
  const payload = {
    employee: {
      employee_id: formData.get("employee_id"),
      full_name: formData.get("full_name"),
      position: {
        position_id: "POS-UI",
        title: "Analista",
        department: "Operaciones",
      },
      salary: {
        amount: parseNumber(formData.get("salary_amount")),
        currency: formData.get("currency"),
        periodicity,
      },
      active: true,
    },
    tax_rules: collectRateLines(taxLines),
    withholding_rules: collectRateLines(withholdingLines),
    bonuses: collectBonusLines(bonusLines),
    persist: formData.get("persist") === "on",
  };
  if (periodicity === "hourly" && workedHours !== null) {
    payload.worked_hours = workedHours;
  }
  try {
    const data = await requestJson("/api/hr/payroll/calculate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    payrollOutput.textContent = formatJson(data);
  } catch (error) {
    payrollOutput.textContent = `Error: ${error.message}`;
  }
});

document.querySelectorAll("[data-add-line]").forEach((button) => {
  button.addEventListener("click", () => {
    addLine(button.dataset.addLine);
  });
});

historyForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  historyOutput.textContent = "Consultando...";
  const formData = new FormData(historyForm);
  const employeeId = formData.get("employee_id");
  const limit = parseNumber(formData.get("limit")) || 10;
  try {
    const data = await requestJson(
      `/api/hr/payroll/history/${encodeURIComponent(employeeId)}?limit=${limit}`
    );
    historyOutput.textContent = formatJson(data);
  } catch (error) {
    historyOutput.textContent = `Error: ${error.message}`;
  }
});

inventoryMoveForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  inventoryMoveOutput.textContent = "Aplicando movimiento...";
  const formData = new FormData(inventoryMoveForm);
  const payload = {
    sku: String(formData.get("sku") || "").trim(),
    movement_type: String(formData.get("movement_type") || "").trim(),
    quantity: parseNumber(formData.get("quantity")),
    reason: String(formData.get("reason") || "").trim(),
  };
  try {
    const data = await requestJson("/api/accounting/inventory/move", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    inventoryMoveOutput.textContent = formatJson(data);
  } catch (error) {
    inventoryMoveOutput.textContent = `Error: ${error.message}`;
  }
});

inventorySnapshotForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  inventorySnapshotOutput.textContent = "Consultando...";
  const formData = new FormData(inventorySnapshotForm);
  const sku = String(formData.get("sku") || "").trim();
  try {
    const data = await requestJson(`/api/accounting/inventory/${encodeURIComponent(sku)}`);
    inventorySnapshotOutput.textContent = formatJson(data);
  } catch (error) {
    inventorySnapshotOutput.textContent = `Error: ${error.message}`;
  }
});

apiConfigStatus.textContent = `API configurada en: ${state.baseUrl}`;
taxLines.className = "line-list";
withholdingLines.className = "line-list";
bonusLines.className = "line-list";
addLine("tax", { name: "ISR", value: "0.10" });
addLine("withholding", { name: "AFP", value: "0.03" });
addLine("bonus", { name: "Bono productividad", value: "0.00" });
