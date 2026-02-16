import { requestJson } from "./api.js";
import { formatJson, parseNumber } from "./utils.js";

export function initInventoryModule() {
  const inventoryMoveForm = document.getElementById("inventory-move-form");
  const inventoryMoveOutput = document.getElementById("inventory-move-output");
  const inventorySnapshotForm = document.getElementById("inventory-snapshot-form");
  const inventorySnapshotOutput = document.getElementById("inventory-snapshot-output");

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
}
