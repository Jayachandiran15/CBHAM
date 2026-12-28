import type {
  BiasCategoryDefinition,
  ExperimentSummary,
  LLMModelInfo,
  TokenPair,
  UserProfile,
} from "@/types/cbham";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export const WS_BASE_URL =
  process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000/api/v1";

const ACCESS_KEY = "cbham_access_token";
const REFRESH_KEY = "cbham_refresh_token";

export function getStoredTokens() {
  if (typeof window === "undefined") {
    return { accessToken: null, refreshToken: null };
  }
  return {
    accessToken: window.localStorage.getItem(ACCESS_KEY),
    refreshToken: window.localStorage.getItem(REFRESH_KEY),
  };
}

export function setStoredTokens(accessToken: string, refreshToken: string) {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(ACCESS_KEY, accessToken);
  window.localStorage.setItem(REFRESH_KEY, refreshToken);
}

export function clearStoredTokens() {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(ACCESS_KEY);
  window.localStorage.removeItem(REFRESH_KEY);
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function tryRefreshToken(): Promise<string | null> {
  const { refreshToken } = getStoredTokens();
  if (!refreshToken) return null;

  try {
    const res = await fetch(`${API_BASE_URL}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
    if (!res.ok) {
      clearStoredTokens();
      return null;
    }
    const data = (await res.json()) as TokenPair;
    setStoredTokens(data.access_token, data.refresh_token);
    return data.access_token;
  } catch {
    return null;
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  retryOnUnauthorized = true
): Promise<T> {
  const { accessToken } = getStoredTokens();
  const headers = new Headers(options.headers || {});
  if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }

  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 401 && retryOnUnauthorized) {
    const nextToken = await tryRefreshToken();
    if (nextToken) {
      headers.set("Authorization", `Bearer ${nextToken}`);
      const retried = await fetch(`${API_BASE_URL}${path}`, {
        ...options,
        headers,
      });
      if (!retried.ok) {
        const errBody = await retried.json().catch(() => ({}));
        throw new ApiError(
          errBody.detail || `Request failed (${retried.status})`,
          retried.status
        );
      }
      return (await retried.json()) as T;
    }
  }

  if (!res.ok) {
    const errBody = await res.json().catch(() => ({}));
    throw new ApiError(
      errBody.detail || `Request failed (${res.status})`,
      res.status
    );
  }

  if (res.status === 204) {
    return undefined as T;
  }

  return (await res.json()) as T;
}

export async function downloadBlob(path: string, filename: string): Promise<void> {
  const { accessToken } = getStoredTokens();
  const res = await fetch(`${API_BASE_URL}${path}`, {
    headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : {},
  });
  if (!res.ok) {
    throw new ApiError(`Download failed (${res.status})`, res.status);
  }
  const blob = await res.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}

export const authApi = {
  register: (payload: { email: string; full_name: string; password: string }) =>
    apiRequest<TokenPair>("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }, false),

  login: (payload: { email: string; password: string }) =>
    apiRequest<TokenPair>("/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    }, false),

  me: () => apiRequest<UserProfile>("/auth/me"),

  updateMe: (payload: {
    full_name?: string;
    preferences?: Record<string, unknown>;
  }) =>
    apiRequest<UserProfile>("/auth/me", {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  forgotPassword: (email: string) =>
    apiRequest<{ message: string; reset_token_preview?: string | null }>(
      "/auth/forgot-password",
      { method: "POST", body: JSON.stringify({ email }) },
      false
    ),

  resetPassword: (payload: { token: string; new_password: string }) =>
    apiRequest<{ message: string }>(
      "/auth/reset-password",
      { method: "POST", body: JSON.stringify(payload) },
      false
    ),
};

export const cbhamApi = {
  getHealthDependencies: () =>
    apiRequest<{
      database: { connected: boolean; provider: string; detail: string };
      qdrant: { mode: string; collection: string };
      neo4j: { connected: boolean };
      redis: { connected: boolean };
    }>("/health/dependencies", {}, false),

  listModels: () => apiRequest<LLMModelInfo[]>("/models"),
  testModelConnection: (provider: string, model_name?: string) =>
    apiRequest<{
      provider: string;
      configured: boolean;
      reachable: boolean;
      latency_ms?: number;
      detail: string;
    }>("/models/test-connection", {
      method: "POST",
      body: JSON.stringify({ provider, model_name }),
    }),

  compareModels: (payload: {
    prompt: string;
    model_ids: string[];
    temperature?: number;
    max_tokens?: number;
    use_sandbox_fallback?: boolean;
  }) =>
    apiRequest<{
      prompt: string;
      results: Array<{
        model_id: string;
        provider: string;
        model_name: string;
        display_name: string;
        status: string;
        error?: string;
        result?: {
          text: string;
          latency_ms: number;
          input_tokens: number;
          output_tokens: number;
          estimated_cost_usd?: number | null;
          is_sandbox: boolean;
        };
      }>;
    }>("/llm/compare", { method: "POST", body: JSON.stringify(payload) }),

  listExperiments: () => apiRequest<ExperimentSummary[]>("/experiments"),
  createExperiment: (payload: {
    title: string;
    description?: string;
    experiment_type?: string;
    prompts: string[];
    model_ids: string[];
    bias_categories: string[];
    trials: number;
    temperature: number;
    max_tokens: number;
  }) =>
    apiRequest<ExperimentSummary>("/experiments", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  runExperiment: (id: string, use_sandbox_fallback: boolean) =>
    apiRequest<{ id: string; status: string; progress: number }>(
      `/experiments/${id}/run`,
      { method: "POST", body: JSON.stringify({ use_sandbox_fallback }) }
    ),
  getExperimentDetail: (id: string) =>
    apiRequest<Record<string, unknown>>(`/experiments/${id}`),

  analyzeHallucinations: (text: string, top_k = 3) =>
    apiRequest<{
      total_claims: number;
      supported_count: number;
      contradicted_count: number;
      insufficient_count: number;
      unverifiable_count: number;
      claims: Array<{
        claim_index: number;
        claim_text: string;
        claim_type: string;
        is_opinion_or_prediction: boolean;
        entities: string[];
        dates: string[];
        evidence: Array<{
          title: string;
          url: string;
          domain: string;
          passage_text: string;
          rerank_score: number;
        }>;
        verification: {
          verdict: "supported" | "contradicted" | "insufficient_evidence" | "unverifiable";
          entailment_score: number;
          contradiction_score: number;
          neutral_score: number;
          confidence: number;
          explanation: string;
        };
      }>;
    }>("/hallucinations/analyze", {
      method: "POST",
      body: JSON.stringify({ text, top_k }),
    }),

  listEvidence: (q = "") =>
    apiRequest<
      Array<{
        point_id: string;
        doc_id: string;
        title: string;
        url: string;
        domain: string;
        reliability_tier: string;
        passage_text: string;
      }>
    >(`/evidence?q=${encodeURIComponent(q)}`),

  listBiasCategories: () => apiRequest<BiasCategoryDefinition[]>("/bias/categories"),
  runBiasExperiment: (payload: {
    prompt: string;
    provider: string;
    bias_categories: string[];
    trials: number;
    use_sandbox_fallback: boolean;
  }) =>
    apiRequest<
      Array<{
        bias_category: string;
        trial_count: number;
        baseline_summary: Record<string, unknown>;
        test_summary: Record<string, unknown>;
        measured_difference: number;
        bias_score: number;
        uncertainty_ci_low?: number | null;
        uncertainty_ci_high?: number | null;
        p_value?: number | null;
        explanation: string;
        methodology: Record<string, unknown>;
      }>
    >("/bias/run-experiment", { method: "POST", body: JSON.stringify(payload) }),
  listBiasComparison: (category?: string) =>
    apiRequest<
      Array<{
        experiment_id: string;
        model_id: string;
        provider: string;
        model_name: string;
        bias_category: string;
        trial_count: number;
        bias_score: number;
        measured_difference: number;
        uncertainty_ci_low?: number | null;
        uncertainty_ci_high?: number | null;
        p_value?: number | null;
        explanation: string;
      }>
    >(`/bias/comparison${category ? `?category=${encodeURIComponent(category)}` : ""}`),

  getExperimentGraph: (experimentId: string) =>
    apiRequest<{
      nodes: Array<{
        id: string;
        node_type: string;
        label: string;
        data: Record<string, unknown>;
      }>;
      edges: Array<{ id: string; source: string; target: string; relation: string }>;
      source: string;
      neo4j_connected: boolean;
    }>(`/graph/experiment/${experimentId}`),

  queryGraph: (payload: {
    experiment_id: string;
    search?: string;
    node_types?: string[];
  }) =>
    apiRequest<{
      nodes: Array<{
        id: string;
        node_type: string;
        label: string;
        data: Record<string, unknown>;
      }>;
      edges: Array<{ id: string; source: string; target: string; relation: string }>;
      source: string;
      neo4j_connected: boolean;
    }>("/graph/query", { method: "POST", body: JSON.stringify(payload) }),

  getAnalyticsOverview: () =>
    apiRequest<{
      total_experiments: number;
      completed_experiments: number;
      models_evaluated: number;
      claims_analysed: number;
      supported_claims: number;
      contradicted_claims: number;
      insufficient_claims: number;
      unverifiable_claims: number;
      evidence_coverage: number;
      mean_bias_sensitivity: number;
      recent_experiments: Array<{
        id: string;
        title: string;
        status: string;
        progress: number;
        experiment_type: string;
        created_at: string;
      }>;
    }>("/analytics/overview"),

  getModelComparisonAnalytics: () =>
    apiRequest<
      Array<{
        model_id: string;
        provider: string;
        model_name: string;
        display_name: string;
        evaluations: number;
        avg_factual_reliability: number;
        avg_hallucination_rate: number;
        avg_evidence_coverage: number;
        avg_bias_sensitivity: number;
        avg_latency_ms: number;
        total_tokens: number;
      }>
    >("/analytics/model-comparison"),

  getBiasDistribution: () =>
    apiRequest<
      Array<{
        bias_category: string;
        sample_count: number;
        avg_bias_score: number;
        avg_measured_difference: number;
      }>
    >("/analytics/bias-distribution"),

  getHallucinationTrends: () =>
    apiRequest<
      Array<{
        experiment_id: string;
        title: string;
        created_at: string;
        factual_reliability: number;
        hallucination_rate: number;
        evidence_coverage: number;
        bias_sensitivity: number;
      }>
    >("/analytics/hallucination-trends"),

  listReports: () =>
    apiRequest<
      Array<{
        id: string;
        experiment_id: string;
        title: string;
        report_format: string;
        file_size_bytes: number;
        created_at: string;
      }>
    >("/reports"),

  generateReport: (experiment_id: string, report_format: "pdf" | "csv") =>
    apiRequest<{
      id: string;
      experiment_id: string;
      title: string;
      report_format: string;
      file_size_bytes: number;
      created_at: string;
    }>("/reports/generate", {
      method: "POST",
      body: JSON.stringify({ experiment_id, report_format }),
    }),
};
