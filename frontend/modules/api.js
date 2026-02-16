import { state } from "./state.js";
import { formatJson, parseDownloadName } from "./utils.js";

function api(path) {
  return `${state.baseUrl}${path}`;
}

function mergeHeaders(options) {
  const headers = new Headers(options.headers || {});
  if (state.currentUserId) {
    headers.set("X-User-Id", state.currentUserId);
  }
  if (state.currentCompanyId) {
    headers.set("X-Company-Id", state.currentCompanyId);
  }
  if (state.currentBranchId) {
    headers.set("X-Branch-Id", state.currentBranchId);
  }
  return headers;
}

export async function requestJson(path, options = {}) {
  const response = await fetch(api(path), {
    ...options,
    headers: mergeHeaders(options),
  });
  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json")
    ? await response.json()
    : await response.text();
  if (!response.ok) {
    throw new Error(typeof payload === "string" ? payload : formatJson(payload));
  }
  return payload;
}

export async function requestBlob(path, options = {}, fallbackFileName = "download.bin") {
  const response = await fetch(api(path), {
    ...options,
    headers: mergeHeaders(options),
  });
  if (!response.ok) {
    const contentType = response.headers.get("content-type") || "";
    const errorPayload = contentType.includes("application/json")
      ? await response.json()
      : await response.text();
    throw new Error(typeof errorPayload === "string" ? errorPayload : formatJson(errorPayload));
  }
  const blob = await response.blob();
  const fileName = parseDownloadName(
    response.headers.get("content-disposition"),
    fallbackFileName
  );
  return { blob, fileName, headers: response.headers };
}
