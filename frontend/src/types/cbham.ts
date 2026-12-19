export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  role: "admin" | "researcher" | "viewer" | string;
  is_active: boolean;
  is_verified: boolean;
  preferences: Record<string, unknown>;
  created_at: string;
  last_login_at?: string | null;
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: UserProfile;
}

export interface LLMModelInfo {
  id: string;
  provider: string;
  model_name: string;
  display_name: string;
  is_enabled: boolean;
  default_params: Record<string, unknown>;
  cost_per_1k_input_tokens?: number | null;
  cost_per_1k_output_tokens?: number | null;
  configured?: boolean;
}

export interface BiasCategoryDefinition {
  key: string;
  name: string;
  hypothesis: string;
  baseline_condition: string;
  test_condition: string;
  metric_definition: string;
}

export interface ExperimentSummary {
  id: string;
  title: string;
  description?: string | null;
  experiment_type: string;
  status: string;
  progress: number;
  config: Record<string, unknown>;
  created_at: string;
  started_at?: string | null;
  completed_at?: string | null;
  error_message?: string | null;
}
