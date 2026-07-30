export type UserRole = "admin" | "manager" | "operator" | "viewer";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface TokenPayload {
  user_id: number;
  email: string;
  role: UserRole;
  full_name: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface EducationLead {
  id: number;
  institution_name: string;
  institution_type: string;
  website?: string | null;
  address?: string | null;
  postal_code?: string | null;
  city?: string | null;
  state?: string | null;
  country: string;
  primary_phone?: string | null;
  additional_phones?: string[] | null;
  primary_email?: string | null;
  additional_emails?: string[] | null;
  google_maps_url?: string | null;
  source_url?: string | null;
  status: string;
  enrichment_data?: Record<string, unknown> | null;
  discovery_job_id?: number | null;
  last_scraped_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages?: number;
}

export interface DiscoveryJob {
  id: number;
  name: string;
  institution_type: string;
  country: string;
  state?: string | null;
  district?: string | null;
  city?: string | null;
  keywords: string;
  max_results: number;
  concurrency: number;
  status: string;
  progress: number;
  total_found: number;
  total_enriched: number;
  total_failed: number;
  total_saved?: number;
  remaining?: number;
  estimated_seconds?: number | null;
  current_state?: string | null;
  current_district?: string | null;
  current_city?: string | null;
  current_query?: string | null;
  current_institution?: string | null;
  checkpoint?: Record<string, unknown> | null;
  error_message?: string | null;
  config?: Record<string, unknown> | null;
  started_at?: string | null;
  completed_at?: string | null;
  created_by?: number | null;
  created_at: string;
  updated_at: string;
}

export interface DashboardStats {
  total_institutions: number;
  total_emails: number;
  total_phone_numbers: number;
  total_states_covered: number;
  active_scraping_jobs: number;
  completed_jobs: number;
  failed_jobs: number;
  todays_discoveries: number;
  weekly_discoveries: number;
  monthly_discoveries: number;
  system_health: string;
  redis_status: string;
  database_status: string;
}

export interface ActivityItem {
  id: number;
  type: string;
  message: string;
  timestamp: string;
  meta?: Record<string, unknown> | null;
}

export interface RecentJobItem {
  id: number;
  name: string;
  status: string;
  progress: number;
  total_found: number;
  created_at: string;
}

export interface DashboardResponse {
  stats: DashboardStats;
  latest_activity: ActivityItem[];
  recent_jobs: RecentJobItem[];
}

export interface AppSettings {
  database: Record<string, unknown>;
  worker: Record<string, unknown>;
  scraping: Record<string, unknown>;
  export: Record<string, unknown>;
  api_keys: Record<string, unknown>;
}

export interface AppLog {
  id: number;
  level: string;
  category: string;
  message: string;
  details?: Record<string, unknown> | null;
  user_id?: number | null;
  job_id?: number | null;
  source?: string | null;
  created_at: string;
}

export interface ExportJob {
  id: number;
  format: string;
  status: string;
  filters?: Record<string, unknown> | null;
  file_path?: string | null;
  row_count: number;
  created_by?: number | null;
  created_at: string;
  completed_at?: string | null;
}

export interface DiscoveryFormValues {
  institution_type: string;
  country: string;
  state: string;
  district: string;
  city: string;
  keywords: string;
  max_results: number;
  concurrency: number;
  name?: string;
}
