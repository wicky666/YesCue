/** Hand-maintained shapes aligned with YesCue Local API 0.1.0 (P1-04 OpenAPI). */

export type ApiErrorBody = {
  error: {
    code: string;
    message: string;
    request_id?: string;
    retryable?: boolean;
    approval_request_id?: string;
  };
};

export type SessionPairResponse = {
  csrf_token: string;
  expires_at: string;
};

export type ObjectView = {
  object_id: string;
  type: string;
  url: string | null;
  title: string | null;
  observed_at: string | null;
};

export type Endorsement = {
  endorsement_id: string;
  object: ObjectView;
  source_type: string;
  dimensions: string[];
  reason: string | null;
  visibility: string;
  status: string;
  version: number;
  occurred_at: string | null;
  imported_at: string | null;
  updated_at: string;
};

export type EndorseResult = {
  endorsement_id: string;
  result_version: number;
  status: string;
  replayed: boolean;
};

export type SearchResponse = {
  items: Endorsement[];
  next_cursor: string | null;
  as_of: string;
};

export type ProfileBucket = { key: string; count: number; evidence_object_ids?: string[] };

export type ProfileResponse = {
  algorithm_version: string;
  sample_count: number;
  endorsement_count?: number;
  as_of: string;
  data_scope?: string;
  topics: ProfileBucket[];
  languages: ProfileBucket[];
  months: ProfileBucket[];
  source_counts?: ProfileBucket[];
  dimension_counts?: ProfileBucket[];
  missing_topics?: number;
  missing_language?: number;
  [key: string]: unknown;
};

export type GraphNode = {
  id: string;
  kind: "person" | "object";
  role?: string;
  label: string;
  peer_key?: string;
  object_id?: string;
  url?: string | null;
  seen?: boolean;
  early?: boolean;
  object_count?: number;
  holder_count?: number;
  jaccard?: number;
  cosine?: number;
  overlap?: number;
};

export type GraphEdge = {
  source: string;
  target: string;
  kind: string;
};

export type GraphEarlyItem = {
  github_repo_id: string;
  full_name: string | null;
  url: string | null;
  score: number;
  support_count: number;
  supporter_peer_keys: string[];
  explanation: string;
};

export type GraphResponse = {
  status: string;
  algorithm_version: string;
  data_scope: string;
  as_of: string;
  message?: string | null;
  known_count: number;
  peer_count: number;
  nodes: GraphNode[];
  edges: GraphEdge[];
  similar_peers: {
    peer_key: string;
    label: string;
    jaccard: number;
    cosine: number;
    overlap: number;
  }[];
  early_items: GraphEarlyItem[];
};

export type DiscoverItem = {
  github_repo_id: string;
  full_name: string;
  url: string | null;
  title: string | null;
  description: string | null;
  language: string | null;
  topics: string[];
  stargazers_count?: number;
  score: number;
  matched_topics: string[];
  reason_codes: string[];
  data_scope: string;
  explanation: string;
  suggested_dimensions?: string[];
  support_count?: number;
  supporter_peer_keys?: string[];
};

export type FeedbackKind = "known" | "irrelevant" | "later";
export type Feedback = {github_repo_id: string; kind: FeedbackKind; updated_at: string};
export type DiscoverResponse = {
  effective_filters: {max_stars?: number; created_within_days?: number};
  ignored_filters: string[];
  source_kind: string;
  status: string;
  algorithm_version: string;
  data_scope: string;
  as_of: string;
  mode?: string;
  profile_sample_count?: number;
  known_count: number;
  candidate_fetched?: number;
  peer_count?: number;
  similar_peers?: {
    peer_key: string;
    label: string;
    jaccard: number;
    cosine: number;
    overlap: number;
  }[];
  query?: Record<string, unknown>;
  items: DiscoverItem[];
  message?: string;
  unavailable?: { capability: string; reason: string }[];
};

export type DiscoveryPeer = {
  peer_id: string;
  peer_key: string;
  display_label: string;
  consent_note: string;
  object_count: number;
  created_at: string;
  expires_at: string | null;
  revoked_at: string | null;
};

export type ClientItem = {
  id: string;
  name: string;
  scopes: string[];
  expires_at: string;
};

export type CreatedClient = ClientItem & { secret: string };

export type ApprovalItem = {
  request_id: string;
  client_id: string;
  operation: string;
  target: string | null;
  client_name: string;
  target_url: string | null;
  before: {reason?: string; dimensions?: string[]; version: number} | null;
  after: {reason?: string; dimensions?: string[]; expected_version?: number};
  expires_at: string;
};

export type GitHubAccount = {
  login: string;
  provider_subject: string;
  scope: string[];
};

export type ImportRun = {
  run_id: string;
  status: string;
  page?: number;
  error_code?: string;
  retry_at?: string;
  counts?: Record<string, number>;
};
