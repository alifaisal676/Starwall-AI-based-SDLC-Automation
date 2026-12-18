-- Starwall AI SDLC v1.1: reference logical core schema (PostgreSQL).
-- NOT a tested production migration; finalize indexes, RLS/grants and retention in Phase 0.
-- Keep n8n's native database separate. Use schema-managed migrations.
CREATE SCHEMA IF NOT EXISTS sdlc;

CREATE TABLE IF NOT EXISTS sdlc.requirements (
  id text PRIMARY KEY,
  jira_key text NOT NULL UNIQUE,
  title text NOT NULL,
  lane text NOT NULL,
  status text NOT NULL,
  business_owner text,
  scope_digest text,
  version bigint NOT NULL DEFAULT 0 CHECK (version >= 0),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS sdlc.specs (
  id text PRIMARY KEY,
  requirement_id text NOT NULL REFERENCES sdlc.requirements(id),
  spec_commit text,
  scope_digest text,
  design_digest text,
  status text NOT NULL,
  version bigint NOT NULL DEFAULT 0,
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS sdlc.units (
  id text PRIMARY KEY,
  spec_id text NOT NULL REFERENCES sdlc.specs(id),
  repo text NOT NULL,
  depends_on jsonb NOT NULL DEFAULT '[]'::jsonb,
  requirement_refs jsonb NOT NULL DEFAULT '[]'::jsonb,
  size text NOT NULL,
  status text NOT NULL DEFAULT 'PLANNED'
);

CREATE TABLE IF NOT EXISTS sdlc.stories (
  jira_key text PRIMARY KEY,
  spec_id text NOT NULL REFERENCES sdlc.specs(id),
  unit_id text NOT NULL REFERENCES sdlc.units(id),
  repo text NOT NULL,
  spec_commit text NOT NULL,
  complexity integer NOT NULL CHECK (complexity BETWEEN 1 AND 10),
  risk_tier text NOT NULL,
  uncertainty text NOT NULL,
  route text NOT NULL,
  status text NOT NULL,
  version bigint NOT NULL DEFAULT 0,
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(spec_id, unit_id)
);

CREATE TABLE IF NOT EXISTS sdlc.story_dependencies (
  story_key text NOT NULL REFERENCES sdlc.stories(jira_key),
  depends_on_story_key text NOT NULL REFERENCES sdlc.stories(jira_key),
  dependency_type text NOT NULL,
  PRIMARY KEY(story_key, depends_on_story_key),
  CHECK (story_key <> depends_on_story_key)
);

CREATE TABLE IF NOT EXISTS sdlc.agent_runs (
  id text PRIMARY KEY,
  attempt integer NOT NULL DEFAULT 1 CHECK (attempt > 0),
  agent_role text NOT NULL,
  subject_kind text NOT NULL,
  subject_key text NOT NULL,
  repo text,
  prompt_set text NOT NULL,
  model_id text NOT NULL,
  runner_digest text,
  policy_version text NOT NULL,
  source_commit text,
  status text NOT NULL,
  trace_id text,
  job_execution_id text UNIQUE,
  cost_usd numeric(12,4) NOT NULL DEFAULT 0,
  input_tokens bigint NOT NULL DEFAULT 0,
  output_tokens bigint NOT NULL DEFAULT 0,
  started_at timestamptz,
  ended_at timestamptz,
  result_ref text,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS sdlc.run_checkpoints (
  run_id text NOT NULL REFERENCES sdlc.agent_runs(id),
  seq integer NOT NULL CHECK (seq > 0),
  branch text,
  head_commit text,
  completed_tasks jsonb NOT NULL DEFAULT '[]'::jsonb,
  evidence_ref text,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY(run_id, seq)
);

CREATE TABLE IF NOT EXISTS sdlc.gate_current (
  id text PRIMARY KEY,
  gate_number integer NOT NULL CHECK (gate_number BETWEEN 1 AND 5),
  subject_kind text NOT NULL,
  subject_key text NOT NULL,
  status text NOT NULL,
  artifact_digest text NOT NULL,
  version bigint NOT NULL DEFAULT 0,
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(gate_number, subject_kind, subject_key)
);

CREATE TABLE IF NOT EXISTS sdlc.gate_decisions (
  id text PRIMARY KEY,
  gate_id text NOT NULL REFERENCES sdlc.gate_current(id),
  decision text NOT NULL,
  artifact_digest text NOT NULL,
  actor_id text NOT NULL,
  actor_role text NOT NULL,
  source text NOT NULL,
  reason text,
  evidence_ref text,
  decided_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS sdlc.event_inbox (
  source text NOT NULL,
  event_id text NOT NULL,
  event_type text NOT NULL,
  subject_kind text NOT NULL,
  subject_key text NOT NULL,
  occurred_at timestamptz,
  received_at timestamptz NOT NULL DEFAULT now(),
  verified_sender jsonb NOT NULL DEFAULT '{}'::jsonb,
  payload_ref text,
  processing_status text NOT NULL DEFAULT 'ACCEPTED',
  PRIMARY KEY(source, event_id)
);

CREATE TABLE IF NOT EXISTS sdlc.event_outbox (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  idempotency_key text NOT NULL UNIQUE,
  event_type text NOT NULL,
  subject_kind text NOT NULL,
  subject_key text NOT NULL,
  event_payload jsonb NOT NULL DEFAULT '{}'::jsonb,
  status text NOT NULL DEFAULT 'PENDING',
  attempts integer NOT NULL DEFAULT 0 CHECK (attempts >= 0),
  visible_at timestamptz NOT NULL DEFAULT now(),
  lease_owner text,
  lease_expires_at timestamptz,
  last_error_code text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS outbox_due_idx
  ON sdlc.event_outbox (status, visible_at, id);

CREATE TABLE IF NOT EXISTS sdlc.tool_calls (
  run_id text NOT NULL REFERENCES sdlc.agent_runs(id),
  seq integer NOT NULL,
  tool text NOT NULL,
  input_digest text,
  decision text NOT NULL,
  evidence_ref text,
  at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY(run_id, seq)
);

CREATE TABLE IF NOT EXISTS sdlc.pull_requests (
  repo text NOT NULL,
  pr_id text NOT NULL,
  story_key text REFERENCES sdlc.stories(jira_key),
  run_id text REFERENCES sdlc.agent_runs(id),
  source_commit text NOT NULL,
  destination_commit text NOT NULL,
  status text NOT NULL,
  provenance_ref text,
  merged_commit text,
  merged_at timestamptz,
  updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY(repo, pr_id)
);

CREATE TABLE IF NOT EXISTS sdlc.ci_certificates (
  id text PRIMARY KEY,
  repo text NOT NULL,
  pr_id text NOT NULL,
  source_commit text NOT NULL,
  destination_commit text NOT NULL,
  build_id text NOT NULL,
  check_manifest_digest text NOT NULL,
  evidence_ref text NOT NULL,
  issued_by text NOT NULL,
  issued_at timestamptz NOT NULL DEFAULT now(),
  expires_at timestamptz,
  FOREIGN KEY(repo, pr_id) REFERENCES sdlc.pull_requests(repo, pr_id),
  UNIQUE(repo, pr_id, source_commit, destination_commit, check_manifest_digest)
);

CREATE TABLE IF NOT EXISTS sdlc.release_candidates (
  id text PRIMARY KEY,
  manifest_digest text NOT NULL UNIQUE,
  status text NOT NULL,
  manifest_ref text NOT NULL,
  gate5_decision_id text REFERENCES sdlc.gate_decisions(id),
  stable_revision text,
  candidate_revision text,
  version bigint NOT NULL DEFAULT 0,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS sdlc.release_items (
  candidate_id text NOT NULL REFERENCES sdlc.release_candidates(id),
  repo text NOT NULL,
  source_commit text NOT NULL,
  image_digest text,
  test_commit text,
  migration_id text,
  PRIMARY KEY(candidate_id, repo)
);

CREATE TABLE IF NOT EXISTS sdlc.deployments (
  id text PRIMARY KEY,
  candidate_id text NOT NULL REFERENCES sdlc.release_candidates(id),
  service text NOT NULL,
  pipeline_execution_id text,
  candidate_revision text,
  stable_revision text,
  traffic_percent integer CHECK (traffic_percent BETWEEN 0 AND 100),
  status text NOT NULL,
  started_at timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz
);

CREATE TABLE IF NOT EXISTS sdlc.feature_activations (
  id text PRIMARY KEY,
  candidate_id text NOT NULL REFERENCES sdlc.release_candidates(id),
  flag_key text NOT NULL,
  status text NOT NULL,
  approved_by text,
  policy_digest text NOT NULL,
  rollout_plan_ref text NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS sdlc.incidents (
  id text PRIMARY KEY,
  error_group text,
  severity text NOT NULL,
  release_candidate_id text REFERENCES sdlc.release_candidates(id),
  bug_jira_key text,
  status text NOT NULL,
  opened_at timestamptz NOT NULL DEFAULT now(),
  resolved_at timestamptz,
  UNIQUE(error_group, release_candidate_id)
);

CREATE TABLE IF NOT EXISTS sdlc.agent_levels (
  agent_role text NOT NULL,
  repo text NOT NULL,
  level integer NOT NULL DEFAULT 0 CHECK (level BETWEEN 0 AND 3),
  effective_policy_version text NOT NULL,
  promoted_at timestamptz,
  last_evaluated_at timestamptz,
  metrics jsonb NOT NULL DEFAULT '{}'::jsonb,
  PRIMARY KEY(agent_role, repo)
);

CREATE TABLE IF NOT EXISTS sdlc.policies (
  name text NOT NULL,
  version integer NOT NULL,
  body jsonb NOT NULL,
  digest text NOT NULL,
  updated_by text NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY(name, version)
);

CREATE TABLE IF NOT EXISTS sdlc.kill_switches (
  id text PRIMARY KEY,
  scope_kind text NOT NULL,
  scope_key text NOT NULL,
  status text NOT NULL,
  reason text NOT NULL,
  activated_by text NOT NULL,
  activated_at timestamptz NOT NULL DEFAULT now(),
  expires_at timestamptz
);

CREATE TABLE IF NOT EXISTS sdlc.operation_leases (
  lease_key text PRIMARY KEY,
  holder text NOT NULL,
  expires_at timestamptz NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS sdlc.audit_events (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  correlation_id text,
  actor_id text NOT NULL,
  action text NOT NULL,
  subject_kind text NOT NULL,
  subject_key text NOT NULL,
  evidence_ref text,
  event_digest text,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS audit_subject_idx
  ON sdlc.audit_events (subject_kind, subject_key, created_at);

-- Security grant pattern (execute as schema owner after creating provisioned roles):
-- REVOKE ALL ON SCHEMA sdlc FROM PUBLIC;
-- REVOKE UPDATE, DELETE ON sdlc.gate_decisions, sdlc.audit_events,
--   sdlc.tool_calls FROM sdlc_app_role;
-- Grant INSERT/SELECT on immutable tables and grant UPDATE on projections only.
-- n8n_db_role has NO rights on schema sdlc. Privileged migration/retention
-- roles must be separately audited. Implement version-CAS in transactions.
