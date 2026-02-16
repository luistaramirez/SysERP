import { requestBlob } from "./api.js";
import { downloadBlob, formatJson } from "./utils.js";

export function initReportsModule() {
  const reportForm = document.getElementById("report-form");
  const reportOutput = document.getElementById("report-output");

  reportForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    reportOutput.textContent = "Exportando...";
    const formData = new FormData(reportForm);
    const columns = String(formData.get("columns") || "")
      .split(",")
      .map((value) => value.trim())
      .filter(Boolean);
    let rows = [];
    try {
      const rowsRaw = String(formData.get("rows_json") || "").trim();
      rows = rowsRaw ? JSON.parse(rowsRaw) : [];
      if (!Array.isArray(rows)) {
        throw new Error("rows_json debe ser un arreglo JSON");
      }
    } catch (error) {
      reportOutput.textContent = `Error: ${error.message}`;
      return;
    }

    const payload = {
      title: String(formData.get("title") || "").trim(),
      file_name: String(formData.get("file_name") || "report").trim(),
      format: String(formData.get("format") || "csv").trim(),
      columns,
      rows,
    };

    try {
      const fallback = `${payload.file_name}.${payload.format === "xlsx" ? "xlsx" : payload.format}`;
      const { blob, fileName } = await requestBlob(
        "/api/reports/export",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        },
        fallback
      );
      downloadBlob(blob, fileName);
      reportOutput.textContent = formatJson({
        ok: true,
        file_name: fileName,
        size_bytes: blob.size,
      });
    } catch (error) {
      reportOutput.textContent = `Error: ${error.message}`;
    }
  });
}
