import type {
  Ad,
  AdIn,
  Advertiser,
  AuditMode,
  AuditRun,
  AuditedAd,
  Finding,
  GuardrailConfig,
  GuardrailConfigIn,
  PageSnapshot,
  RuleMeta,
  SearchTerm,
} from "./types";

const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE_URL}${path}`, init);
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      if (body && typeof body.detail === "string") {
        detail = body.detail;
      }
    } catch {
      // ignore non-JSON error body
    }
    throw new Error(`API ${response.status}: ${detail}`);
  }
  return response.json() as Promise<T>;
}

export const apiClient = {
  listAdvertisers: () => request<Advertiser[]>("/advertisers"),
  createAdvertiser: (payload: { name: string; domain: string }) =>
    request<Advertiser>("/advertisers", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  getConfig: (advertiserId: number) =>
    request<GuardrailConfig>(`/advertisers/${advertiserId}/config`),
  upsertConfig: (advertiserId: number, payload: GuardrailConfigIn) =>
    request<GuardrailConfig>(`/advertisers/${advertiserId}/config`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  listAds: (advertiserId: number) => request<Ad[]>(`/advertisers/${advertiserId}/ads`),
  bulkCreateAds: (advertiserId: number, payload: AdIn[]) =>
    request<Ad[]>(`/advertisers/${advertiserId}/ads`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  uploadSearchTerms: (advertiserId: number, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<SearchTerm[]>(`/advertisers/${advertiserId}/search-terms`, {
      method: "POST",
      body: form,
    });
  },
  runAudit: (advertiserId: number, mode: AuditMode) =>
    request<AuditRun>("/audits", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ advertiser_id: advertiserId, mode }),
    }),
  listAudits: () => request<AuditRun[]>("/audits"),
  getAudit: (runId: number) => request<AuditRun>(`/audits/${runId}`),
  getAuditAds: (runId: number) => request<AuditedAd[]>(`/audits/${runId}/ads`),
  getAuditFindings: (
    runId: number,
    filters?: { severity?: string; rule_id?: string; category?: string; ad_id?: number }
  ) => {
    const params = new URLSearchParams();
    if (filters?.severity) params.set("severity", filters.severity);
    if (filters?.rule_id) params.set("rule_id", filters.rule_id);
    if (filters?.category) params.set("category", filters.category);
    if (filters?.ad_id !== undefined) params.set("ad_id", String(filters.ad_id));
    const qs = params.toString();
    return request<Finding[]>(`/audits/${runId}/findings${qs ? `?${qs}` : ""}`);
  },
  getAuditPages: (runId: number) => request<PageSnapshot[]>(`/audits/${runId}/pages`),
  listRules: () => request<RuleMeta[]>("/rules"),
};
