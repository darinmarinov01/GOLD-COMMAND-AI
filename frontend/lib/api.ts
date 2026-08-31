import type { AnalysisSnapshot, EconomicCalendarSummary, ProviderStatus } from "../types/analysis";

function resolveApiBase(): string {
  const configured = process.env.NEXT_PUBLIC_API_BASE?.trim();
  if (configured) {
    return configured;
  }

  if (typeof window !== "undefined") {
    const protocol = window.location.protocol;
    const host = window.location.hostname;
    return `${protocol}//${host}:8000/api/v1`;
  }

  return "http://localhost:8000/api/v1";
}

const API_BASE = resolveApiBase();

function wsBaseFromApiBase(): string {
  const trimmed = API_BASE.replace(/\/$/, "");
  const root = trimmed.replace(/\/api\/v1$/, "");
  return root.replace(/^http/, "ws");
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`API request failed (${response.status})`);
  }

  return (await response.json()) as T;
}

export function fetchLatestAnalysis(): Promise<AnalysisSnapshot> {
  return request<AnalysisSnapshot>("/analysis/latest");
}

export function generateAnalysis(): Promise<AnalysisSnapshot> {
  return request<AnalysisSnapshot>("/analysis/generate", { method: "POST" });
}

export function fetchProviderStatus(probe = false): Promise<ProviderStatus> {
  const query = probe ? "?probe=true" : "";
  return request<ProviderStatus>(`/providers/status${query}`);
}

export function fetchEconomicCalendarSummary(): Promise<EconomicCalendarSummary> {
  return request<EconomicCalendarSummary>("/economic-calendar/summary");
}

export function providerStatusWsUrl(intervalMs = 1000): string {
  const safeInterval = Math.max(500, Math.min(3000, Math.round(intervalMs)));
  const custom = process.env.NEXT_PUBLIC_WS_BASE?.replace(/\/$/, "");
  if (custom) {
    return `${custom}/api/v1/ws/providers/status?interval_ms=${safeInterval}`;
  }
  return `${wsBaseFromApiBase()}/api/v1/ws/providers/status?interval_ms=${safeInterval}`;
}

export function setPriceOverride(price: number, source = "goldbach_context_menu"): Promise<{ status: string }> {
  return request<{ status: string }>("/price/override", {
    method: "POST",
    body: JSON.stringify({ price, source }),
  });
}
