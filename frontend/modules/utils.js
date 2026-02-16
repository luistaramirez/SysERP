export function formatJson(data) {
  return JSON.stringify(data, null, 2);
}

export function parseNumber(value) {
  if (value === "" || value === null || value === undefined) {
    return null;
  }
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

export function parseDownloadName(contentDisposition, fallback) {
  if (!contentDisposition) {
    return fallback;
  }
  const starMatch = /filename\*=UTF-8''([^;]+)/i.exec(contentDisposition);
  if (starMatch) {
    return decodeURIComponent(starMatch[1]);
  }
  const simpleMatch = /filename="?([^";]+)"?/i.exec(contentDisposition);
  return simpleMatch ? simpleMatch[1] : fallback;
}

export function downloadBlob(blob, fileName) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = fileName;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}
