import { requestBlob, requestJson } from "./api.js";
import { state } from "./state.js";
import { downloadBlob, formatJson, parseNumber } from "./utils.js";

function createBaseLineItem(kind, defaults = {}) {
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
  valueInput.step = kind === "tax" || kind === "withholding" ? "0.001" : "0.01";
  valueInput.placeholder = kind === "tax" || kind === "withholding" ? "Tasa" : "Monto";
  valueInput.value = defaults.value || "";
  valueInput.dataset.role = "value";

  const removeBtn = document.createElement("button");
  removeBtn.type = "button";
  removeBtn.textContent = "Eliminar";
  removeBtn.addEventListener("click", () => item.remove());

  item.append(nameInput, valueInput, removeBtn);
  return item;
}

function createDisciplinaryLine(defaults = {}) {
  const item = document.createElement("div");
  item.className = "line-item disciplinary";
  item.dataset.kind = "disciplinary";

  const actionId = document.createElement("input");
  actionId.type = "text";
  actionId.placeholder = "Action ID";
  actionId.value = defaults.action_id || "";
  actionId.dataset.role = "action_id";

  const reason = document.createElement("input");
  reason.type = "text";
  reason.placeholder = "Razon";
  reason.value = defaults.reason || "";
  reason.dataset.role = "reason";

  const penaltyType = document.createElement("select");
  penaltyType.dataset.role = "penalty_type";
  penaltyType.add(new Option("fixed", "fixed"));
  penaltyType.add(new Option("percentage", "percentage"));
  penaltyType.value = defaults.penalty_type || "fixed";

  const penaltyValue = document.createElement("input");
  penaltyValue.type = "number";
  penaltyValue.step = "0.01";
  penaltyValue.min = "0";
  penaltyValue.placeholder = "Valor";
  penaltyValue.value = defaults.penalty_value || "0";
  penaltyValue.dataset.role = "penalty_value";

  const actionDate = document.createElement("input");
  actionDate.type = "date";
  actionDate.value = defaults.action_date || "";
  actionDate.dataset.role = "action_date";

  const active = document.createElement("input");
  active.type = "checkbox";
  active.checked = defaults.active !== false;
  active.dataset.role = "active";
  active.title = "Activa";

  const removeBtn = document.createElement("button");
  removeBtn.type = "button";
  removeBtn.textContent = "Eliminar";
  removeBtn.addEventListener("click", () => item.remove());

  item.append(actionId, reason, penaltyType, penaltyValue, actionDate, active, removeBtn);
  return item;
}

function collectNameValueLines(container, valueKey) {
  return [...container.querySelectorAll(".line-item")]
    .map((item) => {
      const name = item.querySelector("[data-role='name']").value.trim();
      const value = parseNumber(item.querySelector("[data-role='value']").value);
      if (!name || value === null) {
        return null;
      }
      return { name, [valueKey]: value };
    })
    .filter(Boolean);
}

function collectDisciplinaryLines(container) {
  return [...container.querySelectorAll(".line-item")]
    .map((item) => {
      const actionId = item.querySelector("[data-role='action_id']").value.trim();
      const reason = item.querySelector("[data-role='reason']").value.trim();
      const penaltyType = item.querySelector("[data-role='penalty_type']").value;
      const penaltyValue = parseNumber(item.querySelector("[data-role='penalty_value']").value);
      const actionDate = item.querySelector("[data-role='action_date']").value;
      const active = item.querySelector("[data-role='active']").checked;
      if (!actionId || !reason || penaltyValue === null) {
        return null;
      }
      const line = {
        action_id: actionId,
        reason,
        penalty_type: penaltyType,
        penalty_value: penaltyValue,
        active,
      };
      if (actionDate) {
        line.action_date = actionDate;
      }
      return line;
    })
    .filter(Boolean);
}

function employeePayloadFromForm(formData) {
  return {
    employee_id: String(formData.get("employee_id") || "").trim(),
    full_name: String(formData.get("full_name") || "").trim(),
    position: {
      position_id: String(formData.get("position_id") || "POS-UI").trim(),
      title: String(formData.get("position_title") || "Analista").trim(),
      department: String(formData.get("department") || "Operaciones").trim(),
    },
    salary: {
      amount: parseNumber(formData.get("salary_amount")),
      currency: String(formData.get("currency") || "DOP").trim(),
      periodicity: String(formData.get("periodicity") || "monthly").trim(),
    },
    active: true,
  };
}

export function initPayrollModule() {
  const payrollForm = document.getElementById("payroll-form");
  const payrollOutput = document.getElementById("payroll-output");
  const receiptForm = document.getElementById("receipt-form");
  const receiptOutput = document.getElementById("receipt-output");
  const receiptDownloadForm = document.getElementById("receipt-download-form");
  const receiptDownloadOutput = document.getElementById("receipt-download-output");
  const historyForm = document.getElementById("history-form");
  const historyOutput = document.getElementById("history-output");
  const taxLines = document.getElementById("tax-lines");
  const withholdingLines = document.getElementById("withholding-lines");
  const bonusLines = document.getElementById("bonus-lines");
  const deductionLines = document.getElementById("deduction-lines");
  const disciplinaryLines = document.getElementById("disciplinary-lines");

  const addLine = (kind, defaults = {}) => {
    if (kind === "disciplinary") {
      disciplinaryLines.appendChild(createDisciplinaryLine(defaults));
      return;
    }
    const item = createBaseLineItem(kind, defaults);
    if (kind === "tax") taxLines.appendChild(item);
    if (kind === "withholding") withholdingLines.appendChild(item);
    if (kind === "bonus") bonusLines.appendChild(item);
    if (kind === "deduction") deductionLines.appendChild(item);
  };

  const payrollRulesPayload = () => ({
    tax_rules: collectNameValueLines(taxLines, "rate"),
    withholding_rules: collectNameValueLines(withholdingLines, "rate"),
    bonuses: collectNameValueLines(bonusLines, "amount"),
    fixed_deductions: collectNameValueLines(deductionLines, "amount"),
    disciplinary_actions: collectDisciplinaryLines(disciplinaryLines),
  });

  document.querySelectorAll("[data-add-line]").forEach((button) => {
    button.addEventListener("click", () => addLine(button.dataset.addLine));
  });

  payrollForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    payrollOutput.textContent = "Calculando...";
    const formData = new FormData(payrollForm);
    const periodicity = String(formData.get("periodicity") || "monthly");
    const workedHours = parseNumber(formData.get("worked_hours"));
    const payload = {
      employee: employeePayloadFromForm(formData),
      ...payrollRulesPayload(),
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
      if (data.run_id) {
        state.lastPayrollRunId = data.run_id;
        const runIdInput = receiptForm.querySelector("[name='run_id']");
        if (runIdInput && !runIdInput.value) {
          runIdInput.value = data.run_id;
        }
      }
    } catch (error) {
      payrollOutput.textContent = `Error: ${error.message}`;
    }
  });

  receiptForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    receiptOutput.textContent = "Generando recibo...";
    const formData = new FormData(receiptForm);
    const payrollPositionData = new FormData(payrollForm);
    const payload = {
      format: String(formData.get("format") || "pdf").trim(),
      persist: formData.get("persist") === "on",
      file_name: String(formData.get("file_name") || "").trim(),
      run_id: String(formData.get("run_id") || "").trim(),
      employee: {
        employee_id: String(formData.get("employee_id") || "").trim(),
        full_name: String(formData.get("full_name") || "").trim(),
        position: {
          position_id: String(payrollPositionData.get("position_id") || "POS-UI").trim(),
          title: String(payrollPositionData.get("position_title") || "Analista").trim(),
          department: String(payrollPositionData.get("department") || "Operaciones").trim(),
        },
        salary: {
          amount: parseNumber(formData.get("salary_amount")),
          currency: String(formData.get("currency") || "DOP").trim(),
          periodicity: String(formData.get("periodicity") || "monthly").trim(),
        },
        active: true,
      },
      ...payrollRulesPayload(),
    };

    const workedHours = parseNumber(formData.get("worked_hours"));
    if (payload.employee.salary.periodicity === "hourly" && workedHours !== null) {
      payload.worked_hours = workedHours;
    }
    if (!payload.file_name) delete payload.file_name;
    if (!payload.run_id) delete payload.run_id;

    try {
      const extMap = { pdf: "pdf", csv: "csv", xlsx: "xlsx", excel: "xlsx", txt: "txt" };
      const fallbackName = `${payload.file_name || "payroll"}.${extMap[payload.format] || "pdf"}`;
      const { blob, fileName, headers } = await requestBlob(
        "/api/hr/payroll/receipt",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        },
        fallbackName
      );

      downloadBlob(blob, fileName);
      const receiptId = headers.get("X-Receipt-Id") || "";
      const payrollRunId = headers.get("X-Payroll-Run-Id") || "";
      if (receiptId) {
        state.lastReceiptId = receiptId;
        const receiptIdInput = receiptDownloadForm.querySelector("[name='receipt_id']");
        if (receiptIdInput) {
          receiptIdInput.value = receiptId;
        }
      }
      if (payrollRunId) {
        state.lastPayrollRunId = payrollRunId;
      }
      receiptOutput.textContent = formatJson({
        ok: true,
        file_name: fileName,
        size_bytes: blob.size,
        receipt_id: receiptId,
        payroll_run_id: payrollRunId,
        receipt_sha256: headers.get("X-Receipt-SHA256") || "",
        receipt_signature: headers.get("X-Receipt-Signature") || "",
      });
    } catch (error) {
      receiptOutput.textContent = `Error: ${error.message}`;
    }
  });

  receiptDownloadForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    receiptDownloadOutput.textContent = "Descargando recibo...";
    const formData = new FormData(receiptDownloadForm);
    const receiptId = String(formData.get("receipt_id") || "").trim();
    if (!receiptId) {
      receiptDownloadOutput.textContent = "Error: receipt_id es requerido";
      return;
    }
    try {
      const { blob, fileName, headers } = await requestBlob(
        `/api/hr/payroll/receipts/${encodeURIComponent(receiptId)}`,
        {},
        `receipt_${receiptId}`
      );
      downloadBlob(blob, fileName);
      receiptDownloadOutput.textContent = formatJson({
        ok: true,
        file_name: fileName,
        size_bytes: blob.size,
        receipt_id: headers.get("X-Receipt-Id") || "",
        payroll_run_id: headers.get("X-Payroll-Run-Id") || "",
        receipt_sha256: headers.get("X-Receipt-SHA256") || "",
        receipt_signature: headers.get("X-Receipt-Signature") || "",
      });
    } catch (error) {
      receiptDownloadOutput.textContent = `Error: ${error.message}`;
    }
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

  taxLines.className = "line-list";
  withholdingLines.className = "line-list";
  bonusLines.className = "line-list";
  deductionLines.className = "line-list";
  disciplinaryLines.className = "line-list";

  addLine("tax", { name: "ISR", value: "0.10" });
  addLine("withholding", { name: "AFP", value: "0.03" });
  addLine("bonus", { name: "Bono productividad", value: "2500" });
  addLine("deduction", { name: "Seguro medico", value: "500" });
}
