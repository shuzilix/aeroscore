export interface CheckResult {
  check_id: string;
  status: 'pass' | 'warn' | 'fail' | 'na';
  score: number;
  max_score: number;
  detail: string;
}

export interface SiteScore {
  site: string;
  total_score: number;
  max_score: number;
  percentage: number;
  grade: string;
  checks: CheckResult[];
}
