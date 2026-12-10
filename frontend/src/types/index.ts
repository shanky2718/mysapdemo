export interface User {
  id: number;
  username: string;
  full_name: string;
  email: string;
  role: 'admin' | 'operator' | string;
  is_active: boolean;
}

export interface DashboardKPIs {
  daily_freshwater_l: number;
  recycled_water_l: number;
  cooling_tower_load_pct: number;
  evaporation_loss_l: number;
  blowdown_volume_l: number;
  estimated_operating_cost_inr: number;
  reuse_share_pct: number;
  last_updated: string;
  data_label: string;
}

export interface SystemHealthStatus {
  water_quality_status: string;
  optimisation_engine_status: string;
  database_status: string;
  database_details: string;
  sensor_connection_status: string;
  sap_integration_status: string;
  ml_engine_status: string;
}

export interface DashboardResponse {
  kpis: DashboardKPIs;
  water_consumption_series: Array<{ date: string; total_l: number; evaporation_l: number; blowdown_l: number }>;
  freshwater_vs_recycled_series: Array<{ date: string; freshwater_l: number; recycled_l: number }>;
  cooling_load_series: Array<{ date: string; load_pct: number; ambient_temp_c: number }>;
  water_quality_series: Array<{ date: string; tds_ppm: number; ph: number; ec_us_cm: number }>;
  daily_cost_series: Array<{ date: string; cost_inr: number }>;
  water_distribution: Array<{ name: string; value: number; color: string }>;
  system_health: SystemHealthStatus;
  recent_alerts: Array<{
    id: number;
    action: string;
    module: string;
    details: string;
    severity: string;
    created_at: string;
  }>;
}

export interface SimulationResult {
  id?: number;
  run_code: string;
  cooling_load_pct: number;
  ambient_temp_c: number;
  freshwater_input_l: number;
  wastewater_input_l: number;
  evaporation_rate_pct: number;
  blowdown_rate_pct: number;
  wastewater_tds_ppm: number;
  wastewater_ph: number;
  operating_duration_hr: number;
  circulating_flow_l: number;
  total_water_input_l: number;
  evaporation_loss_l: number;
  blowdown_volume_l: number;
  drift_loss_l: number;
  remaining_water_l: number;
  change_in_stored_water_l: number;
  freshwater_requirement_l: number;
  reuse_contribution_l: number;
  reuse_share_pct: number;
  cycles_of_concentration: number;
  sump_tds_ppm: number;
  mass_balance_residual_l: number;
  mass_balance_equation: string;
  warnings: string[];
  data_label: string;
  created_at?: string;
}

export interface WaterQualityReading {
  id: number;
  timestamp: string;
  source_stream: string;
  ph: number;
  tds_ppm: number;
  ec_us_cm: number;
  temperature_c: number;
  status: 'within_limits' | 'warning' | 'critical' | string;
  data_source: 'simulated' | 'manual' | 'esp32_hardware' | string;
  device_id?: string | null;
  notes?: string | null;
}

export interface OptimisationResult {
  id: number;
  recommendation_code: string;
  cooling_load_pct: number;
  ambient_temp_c: number;
  available_wastewater_l: number;
  wastewater_tds_ppm: number;
  wastewater_ph: number;
  freshwater_price_inr_per_l: number;
  treatment_cost_inr_per_l: number;
  electricity_cost_inr_per_kwh: number;
  recommended_reuse_l: number;
  recommended_freshwater_l: number;
  recommended_blowdown_l: number;
  estimated_treatment_cost_inr: number;
  estimated_freshwater_cost_inr: number;
  estimated_electricity_cost_inr: number;
  estimated_total_cost_inr: number;
  water_quality_status: 'PASS' | 'WARNING' | 'FAIL' | string;
  feasible: boolean;
  solver_method: string;
  solver_status: string;
  explanation: string;
  fallback_used: boolean;
  approval_status: 'pending' | 'approved' | 'rejected' | string;
  data_label: string;
  created_at: string;
}

export interface BaselineMethodMetrics {
  method: string;
  description: string;
  freshwater_l: number;
  recycled_water_l: number;
  blowdown_l: number;
  total_cost_inr: number;
  quality_violation_hours: number;
  projected_sump_tds_ppm: number;
  water_quality_status?: string;
  explanation?: string;
  fallback_used?: boolean;
}

export interface BaselineComparison {
  b1_fixed_rule: BaselineMethodMetrics;
  b2_rule_based: BaselineMethodMetrics;
  b3_aquaopt: BaselineMethodMetrics;
  methodology_note: string;
}
