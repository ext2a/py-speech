const fallbackApiBase = "http://localhost:8000";

export const apiBase = import.meta.env.VITE_API_BASE_URL ?? fallbackApiBase;
export const wsBase =
  import.meta.env.VITE_WS_BASE_URL ??
  apiBase.replace(/^https:\/\//, "wss://").replace(/^http:\/\//, "ws://");

export function exportUrl(callSid: string, format: "json" | "pdf") {
  return `${apiBase}/api/calls/${encodeURIComponent(callSid)}/export.${format}`;
}
