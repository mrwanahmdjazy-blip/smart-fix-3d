export type Lang = "en" | "ar";

export interface ProfileInfo {
  full_name: string;
  language: Lang;
  country: string;
  notifications_enabled: boolean;
}

export interface UserOut {
  id: string;
  email: string;
  role: "user" | "admin";
  is_active: boolean;
  email_verified: boolean;
  created_at: string;
  profile: ProfileInfo;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: UserOut;
}

export interface ComponentInfo {
  id: number;
  slug: string;
  node_name: string;
  name_en: string;
  name_ar: string;
  description_en: string;
  description_ar: string;
  specs: { role?: string; en?: Record<string, string>; ar?: Record<string, string> } & Record<string, unknown>;
  safety_tags: string[];
  related_slugs: string[];
}

export interface AssetInfo {
  id: number;
  asset_uid: string;
  name: string;
  file_url: string;
  preview_url: string;
  version: string;
  license: string;
  is_representative: boolean;
  asset_metadata: Record<string, unknown>;
  animations: unknown[];
}

export interface DeviceModelInfo {
  id: number;
  name: string;
  slug: string;
  version: string;
  release_year: number | null;
  is_supported: boolean;
  manufacturer_id: number;
  manufacturer_name: string;
  category_id: number;
  category_slug: string;
  notes_en: string;
  notes_ar: string;
  asset: AssetInfo | null;
  components: ComponentInfo[];
}

export interface CategoryInfo {
  id: number;
  slug: string;
  name_en: string;
  name_ar: string;
  description_en: string;
  description_ar: string;
  icon: string;
  models: DeviceModelInfo[];
}

export interface ModelSummary {
  id: number;
  name: string;
  slug?: string;
  version: string;
  manufacturer?: string;
  manufacturer_name?: string;
  category_slug: string;
  category_name_en?: string;
  category_name_ar?: string;
  preview_url: string;
}

export interface Cause {
  title: string;
  explanation: string;
  likelihood: "high" | "medium" | "low";
  evidence: string[];
}

export interface AffectedComponent {
  component_id: number;
  component_slug: string;
  node_name: string;
  name: string;
  name_en: string;
  name_ar: string;
  relevance: string;
  confidence: number;
}

export interface Observation {
  source: "text" | "image" | "knowledge" | string;
  detail: string;
}

export interface RecommendedAction {
  action: string;
  priority: "now" | "soon" | "routine" | string;
  safety_note: string | null;
}

export interface Reference {
  title: string;
  publisher: string;
  url: string;
  article_slug?: string;
  article_title_en?: string;
  article_title_ar?: string;
}

export interface DiagnosisResult {
  device_model_id: number;
  device: string;
  problem: string;
  status: "confirmed" | "likely" | "uncertain";
  ai_status?: string;
  confidence: number;
  summary: string;
  possible_causes: Cause[];
  affected_components: AffectedComponent[];
  observations: Observation[];
  recommended_actions: RecommendedAction[];
  follow_up_questions: string[];
  clarifications?: { question: string; answer: string }[];
  safety_level: "normal" | "caution" | "danger";
  professional_help_required: boolean;
  safety: {
    level: string;
    reasons?: string[];
    reasons_ar?: string[];
    professional_help_required?: boolean;
    notices?: { en: string; ar: string }[];
  };
  references: Reference[];
  language: string;
}

export interface ClarifyQuestion {
  question: string;
  why_it_matters: string;
  options: string[];
}

export interface ClarifyResponse {
  questions: ClarifyQuestion[];
  summary: string;
  safety_level: "normal" | "caution" | "danger";
  professional_help_required: boolean;
  safety: DiagnosisResult["safety"];
}

export interface DiagnosticOut {
  id: number;
  report_number: string;
  device_model_id: number;
  model_name: string;
  manufacturer: string;
  category_slug: string;
  version: string;
  problem_description: string;
  symptoms: string[];
  answers: Record<string, string>;
  language: Lang;
  status: "confirmed" | "likely" | "uncertain";
  confidence: number;
  summary: string;
  safety_level: "normal" | "caution" | "danger";
  professional_help_required: boolean;
  result: DiagnosisResult;
  images: { id: number; url: string; original_name: string; mime_type: string }[];
  screenshots: string[];
  has_report: boolean;
  share_token: string | null;
  provider: string;
  model_used: string;
  created_at: string;
  updated_at: string;
}

export interface DiagnosticSummary {
  id: number;
  report_number: string;
  model_name: string;
  manufacturer: string;
  category_slug: string;
  problem_description: string;
  status: "confirmed" | "likely" | "uncertain";
  confidence: number;
  safety_level: string;
  language: Lang;
  screenshot_count: number;
  has_report?: boolean;
  created_at: string;
}

export interface NotificationOut {
  id: number;
  kind: string;
  title_en: string;
  title_ar: string;
  body_en: string;
  body_ar: string;
  read: boolean;
  created_at: string;
}

export interface SavedDeviceOut {
  id: number;
  nickname: string;
  serial_note: string;
  model: ModelSummary | null;
}

export interface OverviewOut {
  user: UserOut;
  notifications: NotificationOut[];
  unread_notifications: number;
  recent_diagnostics: DiagnosticSummary[];
  diagnostic_count: number;
  recent_models: ModelSummary[];
  favorites: ModelSummary[];
  saved_devices: SavedDeviceOut[];
}

export interface KnowledgeSummary {
  id: number;
  slug: string;
  category: string;
  title_en: string;
  title_ar: string;
  summary_en: string;
  summary_ar: string;
  tags: string[];
  updated_at: string;
  references: { title: string; publisher: string; url: string; accessed_at: string }[];
  body_en?: string;
  body_ar?: string;
}

export interface AssistantReply {
  reply: string;
  follow_up_questions: string[];
  needs_clarification?: boolean;
  safety_level: "normal" | "caution" | "danger";
  professional_help_required: boolean;
  safety: DiagnosisResult["safety"];
  references: Reference[];
}
