-- Starwall AI SDLC — application schema (database "sdlc", schema "sdlc").
-- Built for the as-built M1–M4 flow (n8n -> gateway/Lambdas -> human approval -> Jira),
-- borrowing ideas from Documents/Starwall_AI_SDLC_v1.1_Postgres_Schema.sql.
-- Rules:
--   * Every AI output is stored as a numbered version; nothing is overwritten.
--   * Approvals are append-only records (who, when, which version). A Jira comment is never an approval.
--   * Every write to Jira goes through jira_writes with an idempotency key, so retries never duplicate
--     and dry_run mode leaves a full record of what WOULD have been written.

CREATE SCHEMA IF NOT EXISTS sdlc;
SET search_path = sdlc;

-- ---------------------------------------------------------------- settings
-- Editable without restarting anything (e.g. the sprint label).
CREATE TABLE settings (
  key         text PRIMARY KEY,
  value       text NOT NULL,
  description text,
  updated_at  timestamptz NOT NULL DEFAULT now()
);
INSERT INTO settings (key, value, description) VALUES
  ('trigger_label',  'ai-analyze',  'Jira label that selects stories to process (later the sprint label, e.g. December)'),
  ('trigger_issue_types','Story',  'Comma list; the sprint label is also on Tasks/Bugs, so only these types are processed'),
  ('done_label',     'AI-analyzed', 'Label added after a story was processed (live mode only)'),
  ('jira_write_mode','dry_run',     'dry_run = record Jira writes only; live = really write to Jira'),
  ('teams_notify',   'true',        'Send approval requests to the Teams chat');

-- ---------------------------------------------------------------- stories
-- One row per Jira story the pipeline has seen. "stage" is where it is now.
CREATE TABLE stories (
  jira_key       text PRIMARY KEY,                    -- e.g. SW-3480
  title          text NOT NULL,
  sprint_label   text,
  jira_snapshot  jsonb NOT NULL DEFAULT '{}'::jsonb,   -- the fetched issue (summary, description, labels, components, figma links)
  stage          text NOT NULL DEFAULT 'new'
                 CHECK (stage IN ('new','repos','analysis','design','specs','backlog','done','failed','cancelled')),
  status         text NOT NULL DEFAULT 'running'
                 CHECK (status IN ('running','waiting_approval','done','failed','cancelled')),
  repos          text[] NOT NULL DEFAULT '{}',          -- confirmed repositories
  created_at     timestamptz NOT NULL DEFAULT now(),
  updated_at     timestamptz NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------- runs
-- Every call to the gateway or a Lambda: cost, tokens, success, for audit and cost reports.
CREATE TABLE runs (
  id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  jira_key       text NOT NULL REFERENCES stories(jira_key),
  step           text NOT NULL CHECK (step IN ('choose_repos','code_finder','analysis','design','backlog','specs_writer','figma','render_diagram')),
  repo           text,
  provider       text,
  model          text,
  input_tokens   integer NOT NULL DEFAULT 0,
  output_tokens  integer NOT NULL DEFAULT 0,
  status         text NOT NULL CHECK (status IN ('ok','error')),
  http_status    integer,
  error          text,
  duration_ms    integer,
  n8n_execution  text,                                 -- n8n execution id, to find the run in the n8n UI
  created_at     timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX runs_story_idx ON runs (jira_key, created_at);

-- ---------------------------------------------------------------- M2: repo choice + code findings
CREATE TABLE repo_choices (
  id                 bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  jira_key           text NOT NULL REFERENCES stories(jira_key),
  source             text NOT NULL CHECK (source IN ('jira','ai','human')),
  repos              jsonb NOT NULL,                   -- [{repo, reason, confidence}]
  needs_confirmation boolean NOT NULL DEFAULT false,
  run_id             bigint REFERENCES runs(id),
  created_at         timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE code_findings (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  jira_key    text NOT NULL REFERENCES stories(jira_key),
  repo        text NOT NULL,
  branch      text,
  commit_id   text,                                    -- pinned commit the findings are based on
  findings    jsonb NOT NULL,                          -- {summary, relevant_files[], unknowns[], files_read[]}
  run_id      bigint REFERENCES runs(id),
  created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX code_findings_story_idx ON code_findings (jira_key, created_at);

-- ---------------------------------------------------------------- M1 / M3 / M4 versioned outputs
-- One table per artifact kind, same shape: version number per story, JSON body, review status.
CREATE TABLE analyses (
  id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  jira_key       text NOT NULL REFERENCES stories(jira_key),
  version        integer NOT NULL CHECK (version > 0),
  analysis       jsonb NOT NULL,                       -- RequirementAnalysis shape
  code_findings  jsonb NOT NULL DEFAULT '{}'::jsonb,   -- combined findings that were sent to the model
  status         text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','approved','rejected','superseded')),
  run_id         bigint REFERENCES runs(id),
  created_at     timestamptz NOT NULL DEFAULT now(),
  UNIQUE (jira_key, version)
);

CREATE TABLE designs (
  id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  jira_key        text NOT NULL REFERENCES stories(jira_key),
  version         integer NOT NULL CHECK (version > 0),
  analysis_id     bigint NOT NULL REFERENCES analyses(id),
  repos           text[] NOT NULL DEFAULT '{}',
  design          jsonb NOT NULL,                      -- SystemDesign shape
  warnings        jsonb NOT NULL DEFAULT '[]'::jsonb,
  figma_text      text,
  reviewer_notes  text,                                -- notes that produced THIS version (revision input)
  status          text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','approved','rejected','superseded')),
  specs_folder    text,                                -- designs/<KEY>/v<N> after specs_writer
  specs_commit    text,
  specs_url       text,
  run_id          bigint REFERENCES runs(id),
  created_at      timestamptz NOT NULL DEFAULT now(),
  UNIQUE (jira_key, version)
);

CREATE TABLE backlogs (
  id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  jira_key        text NOT NULL REFERENCES stories(jira_key),
  version         integer NOT NULL CHECK (version > 0),
  design_id       bigint NOT NULL REFERENCES designs(id),
  backlog         jsonb NOT NULL,                      -- Backlog shape {summary, tasks[], notes[]}
  warnings        jsonb NOT NULL DEFAULT '[]'::jsonb,
  reviewer_notes  text,
  status          text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','approved','rejected','superseded')),
  run_id          bigint REFERENCES runs(id),
  created_at      timestamptz NOT NULL DEFAULT now(),
  UNIQUE (jira_key, version)
);

-- ---------------------------------------------------------------- approvals
-- An approval request = one n8n Form link sent to Teams. The token in the link identifies it.
CREATE TABLE approval_requests (
  token         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  jira_key      text NOT NULL REFERENCES stories(jira_key),
  subject_kind  text NOT NULL CHECK (subject_kind IN ('repo_choice','analysis','design','backlog')),
  subject_id    bigint NOT NULL,                       -- id in repo_choices / analyses / designs / backlogs
  status        text NOT NULL DEFAULT 'open' CHECK (status IN ('open','decided','expired')),
  teams_sent    boolean NOT NULL DEFAULT false,
  created_at    timestamptz NOT NULL DEFAULT now(),
  decided_at    timestamptz
);
-- at most one open request per artifact
CREATE UNIQUE INDEX approval_requests_open_idx ON approval_requests (subject_kind, subject_id) WHERE status = 'open';

-- Append-only decisions (never UPDATE or DELETE these).
CREATE TABLE approvals (
  id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  token         uuid NOT NULL REFERENCES approval_requests(token),
  jira_key      text NOT NULL REFERENCES stories(jira_key),
  subject_kind  text NOT NULL,
  subject_id    bigint NOT NULL,
  version       integer,
  decision      text NOT NULL CHECK (decision IN ('approved','rejected','revise')),
  actor         text NOT NULL,                         -- who decided (name typed in the form for now)
  actor_role    text,                                  -- developer / architect / tech lead
  notes         text,                                  -- reviewer notes; feed the next revision
  decided_at    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX approvals_story_idx ON approvals (jira_key, decided_at);

CREATE OR REPLACE FUNCTION forbid_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION '% is append-only', TG_TABLE_NAME;
END $$;
CREATE TRIGGER approvals_append_only BEFORE UPDATE OR DELETE ON approvals
  FOR EACH ROW EXECUTE FUNCTION forbid_change();

-- ---------------------------------------------------------------- Jira writes (idempotent, dry-run aware)
CREATE TABLE jira_writes (
  id               bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  idempotency_key  text NOT NULL UNIQUE,               -- e.g. 'SW-3480:backlog:v2:task:7' or 'SW-3480:analysis-comment:v1'
  jira_key         text NOT NULL REFERENCES stories(jira_key),
  kind             text NOT NULL CHECK (kind IN ('comment','task','link','label')),
  mode             text NOT NULL CHECK (mode IN ('dry_run','live')),
  payload          jsonb NOT NULL,                     -- exactly what is / would be sent to Jira
  status           text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','done','failed','skipped')),
  result_key       text,                               -- created issue key or comment id (live)
  error            text,
  created_at       timestamptz NOT NULL DEFAULT now(),
  updated_at       timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX jira_writes_story_idx ON jira_writes (jira_key, created_at);

-- ---------------------------------------------------------------- M0 smoke test
CREATE TABLE healthcheck (
  id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  note       text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

-- keep updated_at fresh
CREATE OR REPLACE FUNCTION touch_updated_at() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN NEW.updated_at := now(); RETURN NEW; END $$;
CREATE TRIGGER stories_touch     BEFORE UPDATE ON stories     FOR EACH ROW EXECUTE FUNCTION touch_updated_at();
CREATE TRIGGER jira_writes_touch BEFORE UPDATE ON jira_writes FOR EACH ROW EXECUTE FUNCTION touch_updated_at();
CREATE TRIGGER settings_touch    BEFORE UPDATE ON settings    FOR EACH ROW EXECUTE FUNCTION touch_updated_at();
