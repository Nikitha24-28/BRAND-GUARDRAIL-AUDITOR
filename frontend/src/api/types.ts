export type Severity = "info" | "low" | "medium" | "high" | "critical";
export type AuditMode = "pre" | "post";
export type AdvertiserCategory = "general" | "finance" | "health";

export interface Advertiser {
  id: number;
  name: string;
  domain: string;
}

export interface GuardrailConfigIn {
  advertiser_name: string;
  domain: string;
  category: AdvertiserCategory;
  brand_terms: string[];
  competitor_terms: string[];
  excluded_url_patterns: string[];
  allowed_domains: string[];
  banned_phrases: string[];
  required_disclaimers: Record<string, string>;
}

export interface GuardrailConfig extends GuardrailConfigIn {
  id: number;
  advertiser_id: number;
  version: number;
  created_at: string;
}

export interface AdIn {
  campaign: string;
  ad_group: string;
  headlines: string[];
  descriptions: string[];
  final_url: string;
  source: "original" | "ai_generated";
}

export interface Ad extends AdIn {
  id: number;
  advertiser_id: number;
  created_at: string;
}

export interface SearchTerm {
  id: number;
  advertiser_id: number;
  term: string;
  impressions: number;
  clicks: number;
  matched_ad_id: number | null;
  final_url: string | null;
  created_at: string;
}

export interface AuditRunSummary {
  total_findings?: number;
  ads_audited?: number;
  by_severity?: Record<Severity, number>;
  by_category?: Record<string, number>;
  top_rules?: Array<{ rule_id: string; count: number }>;
}

export interface AuditRun {
  id: number;
  advertiser_id: number;
  config_version: number;
  mode: AuditMode;
  started_at: string;
  finished_at: string | null;
  overall_score: number | null;
  label: "pass" | "warning" | "fail" | string | null;
  summary: AuditRunSummary;
}

export interface AuditedAd {
  ad: Ad;
  score: number;
  finding_counts: Record<Severity, number>;
}

export interface Finding {
  id: number;
  run_id: number;
  ad_id: number | null;
  search_term_id: number | null;
  rule_id: string;
  category: string;
  severity: Severity;
  message: string;
  evidence: string | null;
  suggested_fix: string | null;
}

export interface PageSnapshot {
  id: number;
  run_id: number;
  url: string;
  final_url: string | null;
  status_code: number | null;
  redirect_chain: Array<{ url: string; status: number } | string>;
  title: string | null;
  h1: string | null;
  text_excerpt: string | null;
  text_full: string | null;
  noindex: boolean;
  load_ms: number | null;
  error: string | null;
}

export interface RuleMeta {
  id: string;
  name: string;
  category: string;
  severity: Severity;
  description: string;
}
