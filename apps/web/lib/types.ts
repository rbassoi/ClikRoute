export type Carrier = {
  id: string;
  name: string;
  tech_identifier: string;
  webhook_enabled: boolean;
  country: string | null;
  region: string | null;
  address: string | null;
  comments: string | null;
  contract_company: string | null;
  credibility: number | null;
  is_trusted_customer: boolean;
  inbound_traffic_allowed: boolean;
  outbound_traffic_allowed: boolean;
  is_test: boolean;
  self_signed_up: boolean;
  created_at: string;
};

export type CarrierAccount = {
  id: string;
  carrier_id: string;
  currency: string;
  balance: number;
  balance_updated_at: string | null;
  credit_limit: number | null;
  billing_model: "prepaid" | "postpaid";
  manager: string | null;
  description: string | null;
  send_balance_alerts: boolean;
  credit_threshold_1: number | null;
  credit_threshold_2: number | null;
  credit_threshold_3: number | null;
  credit_threshold_4: number | null;
  credit_threshold_5: number | null;
  balance_threshold_1: number | null;
  balance_threshold_2: number | null;
  balance_threshold_3: number | null;
  balance_threshold_4: number | null;
  balance_threshold_5: number | null;
  is_default: boolean;
  created_at: string;
  over_limit: boolean;
};

export type CarrierAgreement = {
  id: string;
  carrier_id: string;
  carrier_account_id: string | null;
  agreement_code: string | null;
  company_registered_name: string | null;
  incoming: boolean;
  outgoing: boolean;
  is_active: boolean;
  start_date: string;
  end_date: string;
  attachment_link: string | null;
  document_link: string | null;
  created_at: string;
};

export type MarginSummary = {
  total_calls: number;
  total_minutes: number;
  gross_revenue: number;
  total_cost: number;
  net_profit: number;
  margin_percentage: number;
};

export type CallMarginLog = {
  id: string;
  call_id: string;
  account_id: string;
  carrier_id: string | null;
  destination_number: string;
  was_ported: boolean;
  original_carrier: string | null;
  current_carrier: string | null;
  duration_seconds: number;
  estimated_cost: number;
  estimated_revenue: number;
  net_margin: number;
  best_possible_cost: number | null;
  is_route_deviation: boolean;
  policy_carrier_id: string | null;
  resolved_region: string | null;
  applied_cost_rate: number | null;
  applied_sell_rate: number | null;
  processed_at: string;
};

export type PaginatedCalls = {
  total: number;
  page: number;
  page_size: number;
  items: CallMarginLog[];
};

export type UploadResult = {
  total_rows: number;
  ok_rows: number;
  error_rows: number;
  errors: Array<Record<string, unknown>>;
};

export type UploadBatchResponse = {
  batch_id: string;
  status: string;
};

export type UploadBatchStatus = {
  id: string;
  type: string;
  filename: string;
  status: string;
  total_rows: number;
  ok_rows: number;
  error_rows: number;
  error_log: Array<Record<string, unknown>>;
};

export type RoutingPositionAction = "route" | "block" | "redirect";

export type RoutingPositionCarrier = {
  id: string;
  carrier_id: string;
  weight_percent: number;
};

export type RoutingPosition = {
  id: string;
  position: number;
  action: RoutingPositionAction;
  redirect_table_id: string | null;
  carriers: RoutingPositionCarrier[];
};

export type RoutingRule = {
  id: string;
  routing_table_id: string;
  prefix: string;
  account_id: string | null;
  positions: RoutingPosition[];
};

export type PatternSuggestion = {
  carrier_id: string;
  carrier_name: string;
  metric_value: number;
  metric_label: string;
};

export type RoutingTable = {
  id: string;
  name: string;
  status: "draft" | "active" | "archived";
  version: number;
  cloned_from_id: string | null;
  activates_at: string;
  deactivates_at: string | null;
  created_at: string;
};

export type RoutingTableDetail = RoutingTable & { rules: RoutingRule[] };

export type MarginPolicy = {
  id: string;
  account_id: string | null;
  scope_level: "global" | "country" | "region" | "prefix";
  scope_value: string | null;
  margin_type: "percentage" | "fixed";
  margin_value: number;
  created_at: string;
};

export type PricelistGenerateResult = {
  account_id: string;
  rates_updated: number;
};

export type Account = {
  id: string;
  name: string;
  billing_model: "prepaid" | "postpaid";
  balance: number;
  credit_limit: number | null;
  currency: string;
  created_at: string;
  over_limit: boolean;
};

export type CarrierBilling = {
  account_id: string;
  carrier_id: string;
  name: string;
  tech_identifier: string;
  billing_model: string;
  balance: number;
  credit_limit: number | null;
  currency: string;
  is_default: boolean;
  over_limit: boolean;
};
