-- Functions the n8n workflows call. Each takes ONE jsonb argument (n8n passes JSON.stringify(...) as $1)
-- and returns jsonb, so a workflow step = one Postgres node = one transaction.
SET search_path = sdlc;

-- ---------------------------------------------------------------- helpers
CREATE OR REPLACE FUNCTION get_settings() RETURNS jsonb LANGUAGE sql STABLE AS $$
  SELECT coalesce(jsonb_object_agg(key, value), '{}'::jsonb) FROM sdlc.settings;
$$;

-- Log one gateway/Lambda call. j: {key, step, repo?, response?, status, http_status?, error?, duration_ms?, execution?}
CREATE OR REPLACE FUNCTION log_run(j jsonb) RETURNS bigint LANGUAGE plpgsql AS $$
DECLARE r jsonb := coalesce(j->'response', '{}'::jsonb); rid bigint;
BEGIN
  INSERT INTO sdlc.runs (jira_key, step, repo, provider, model, input_tokens, output_tokens, status,
                         http_status, error, duration_ms, n8n_execution)
  VALUES (j->>'key', j->>'step', j->>'repo', r->>'provider', r->>'model',
          coalesce((r->>'input_tokens')::int, 0), coalesce((r->>'output_tokens')::int, 0),
          coalesce(j->>'status', 'ok'), (j->>'http_status')::int, left(j->>'error', 4000),
          (j->>'duration_ms')::int, j->>'execution')
  RETURNING id INTO rid;
  RETURN rid;
END $$;

-- Open an approval request for an artifact (closes any older open request for the same story + kind).
CREATE OR REPLACE FUNCTION open_approval(p_key text, p_kind text, p_id bigint) RETURNS uuid LANGUAGE plpgsql AS $$
DECLARE t uuid;
BEGIN
  UPDATE sdlc.approval_requests SET status = 'expired'
   WHERE jira_key = p_key AND subject_kind = p_kind AND status = 'open';
  INSERT INTO sdlc.approval_requests (jira_key, subject_kind, subject_id) VALUES (p_key, p_kind, p_id)
  RETURNING token INTO t;
  RETURN t;
END $$;

-- ---------------------------------------------------------------- M1 / M2
-- j: {key, title, sprint_label, snapshot}
CREATE OR REPLACE FUNCTION save_story(j jsonb) RETURNS jsonb LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO sdlc.stories (jira_key, title, sprint_label, jira_snapshot, stage, status)
  VALUES (j->>'key', j->>'title', j->>'sprint_label', coalesce(j->'snapshot', '{}'::jsonb), 'repos', 'running')
  ON CONFLICT (jira_key) DO UPDATE
    SET title = EXCLUDED.title, sprint_label = EXCLUDED.sprint_label, jira_snapshot = EXCLUDED.jira_snapshot,
        stage = 'repos', status = 'running';
  RETURN jsonb_build_object('key', j->>'key', 'settings', sdlc.get_settings());
END $$;

-- j: {key, response, duration_ms, execution}
CREATE OR REPLACE FUNCTION save_repo_choice(j jsonb) RETURNS jsonb LANGUAGE plpgsql AS $$
DECLARE rid bigint; r jsonb := j->'response'; v_repos text[];
BEGIN
  rid := sdlc.log_run(j || '{"step":"choose_repos"}');
  SELECT array_agg(x->>'repo') INTO v_repos FROM jsonb_array_elements(r->'repos') x;
  INSERT INTO sdlc.repo_choices (jira_key, source, repos, needs_confirmation, run_id)
  VALUES (j->>'key', coalesce(r->>'source', 'ai'), r->'repos', coalesce((r->>'needs_confirmation')::boolean, false), rid);
  UPDATE sdlc.stories SET repos = coalesce(v_repos, '{}') WHERE jira_key = j->>'key';
  RETURN jsonb_build_object('run_id', rid, 'repos', to_jsonb(coalesce(v_repos, '{}')));
END $$;

-- j: {key, repo, response?, status, http_status, error?, duration_ms, execution}
CREATE OR REPLACE FUNCTION save_findings(j jsonb) RETURNS jsonb LANGUAGE plpgsql AS $$
DECLARE rid bigint; r jsonb := j->'response'; fid bigint;
BEGIN
  rid := sdlc.log_run(j || '{"step":"code_finder"}');
  IF j->>'status' = 'ok' THEN
    INSERT INTO sdlc.code_findings (jira_key, repo, branch, commit_id, findings, run_id)
    VALUES (j->>'key', j->>'repo', r->>'branch', r->>'commit',
            jsonb_build_object('summary', r->'summary', 'relevant_files', coalesce(r->'relevant_files', '[]'),
                               'unknowns', coalesce(r->'unknowns', '[]'), 'files_read', coalesce(r->'files_read', '[]')),
            rid)
    RETURNING id INTO fid;
  END IF;
  RETURN jsonb_build_object('run_id', rid, 'findings_id', fid);
END $$;

-- j: {key, response (gateway /analyze-requirement), code_findings, duration_ms, execution}
CREATE OR REPLACE FUNCTION save_analysis(j jsonb) RETURNS jsonb LANGUAGE plpgsql AS $$
DECLARE rid bigint; v int; aid bigint; t uuid;
BEGIN
  rid := sdlc.log_run(j || '{"step":"analysis"}');
  UPDATE sdlc.analyses SET status = 'superseded' WHERE jira_key = j->>'key' AND status = 'pending';
  SELECT coalesce(max(version), 0) + 1 INTO v FROM sdlc.analyses WHERE jira_key = j->>'key';
  INSERT INTO sdlc.analyses (jira_key, version, analysis, code_findings, run_id)
  VALUES (j->>'key', v, j->'response'->'analysis', coalesce(j->'code_findings', '{}'), rid)
  RETURNING id INTO aid;
  t := sdlc.open_approval(j->>'key', 'analysis', aid);
  UPDATE sdlc.stories SET stage = 'analysis', status = 'waiting_approval' WHERE jira_key = j->>'key';
  RETURN jsonb_build_object('analysis_id', aid, 'version', v, 'token', t, 'run_id', rid);
END $$;

-- ---------------------------------------------------------------- review page + decisions
-- Everything the review page needs for one token.
CREATE OR REPLACE FUNCTION get_review(p_token text) RETURNS jsonb LANGUAGE plpgsql STABLE AS $$
DECLARE q sdlc.approval_requests; art jsonb; st sdlc.stories;
BEGIN
  BEGIN
    SELECT * INTO q FROM sdlc.approval_requests WHERE token = p_token::uuid;
  EXCEPTION WHEN invalid_text_representation THEN RETURN jsonb_build_object('error', 'Invalid link');
  END;
  IF q.token IS NULL THEN RETURN jsonb_build_object('error', 'Unknown link'); END IF;
  SELECT * INTO st FROM sdlc.stories WHERE jira_key = q.jira_key;
  art := CASE q.subject_kind
    WHEN 'analysis' THEN (SELECT to_jsonb(a) FROM sdlc.analyses a WHERE id = q.subject_id)
    WHEN 'design'   THEN (SELECT to_jsonb(d) FROM sdlc.designs d WHERE id = q.subject_id)
    WHEN 'backlog'  THEN (SELECT to_jsonb(b) FROM sdlc.backlogs b WHERE id = q.subject_id)
    WHEN 'repo_choice' THEN (SELECT to_jsonb(c) FROM sdlc.repo_choices c WHERE id = q.subject_id)
  END;
  RETURN jsonb_build_object(
    'token', q.token, 'status', q.status, 'subject_kind', q.subject_kind, 'subject_id', q.subject_id,
    'key', q.jira_key, 'title', st.title, 'story_repos', to_jsonb(st.repos), 'artifact', art,
    'history', (SELECT coalesce(jsonb_agg(jsonb_build_object('kind', subject_kind, 'version', version, 'decision', decision,
                  'actor', actor, 'notes', notes, 'at', decided_at) ORDER BY decided_at), '[]')
                FROM sdlc.approvals WHERE jira_key = q.jira_key),
    'settings', sdlc.get_settings());
END $$;

-- j: {token, decision: approved|rejected|revise, actor, actor_role, notes}
CREATE OR REPLACE FUNCTION record_decision(j jsonb) RETURNS jsonb LANGUAGE plpgsql AS $$
DECLARE q sdlc.approval_requests; v int; new_status text; dec text := j->>'decision';
BEGIN
  IF dec NOT IN ('approved','rejected','revise') THEN RETURN jsonb_build_object('error', 'Unknown decision'); END IF;
  IF coalesce(trim(j->>'actor'), '') = '' THEN RETURN jsonb_build_object('error', 'Please enter your name'); END IF;
  IF dec = 'revise' AND coalesce(trim(j->>'notes'), '') = '' THEN
    RETURN jsonb_build_object('error', 'Please write what should change (reviewer notes)');
  END IF;
  BEGIN
    SELECT * INTO q FROM sdlc.approval_requests WHERE token = (j->>'token')::uuid FOR UPDATE;
  EXCEPTION WHEN invalid_text_representation THEN RETURN jsonb_build_object('error', 'Invalid link');
  END;
  IF q.token IS NULL THEN RETURN jsonb_build_object('error', 'Unknown link'); END IF;
  IF q.status <> 'open' THEN RETURN jsonb_build_object('error', 'This review was already decided or replaced by a newer version'); END IF;

  new_status := CASE dec WHEN 'approved' THEN 'approved' ELSE 'rejected' END;
  IF q.subject_kind = 'analysis' THEN
    UPDATE sdlc.analyses SET status = new_status WHERE id = q.subject_id RETURNING version INTO v;
  ELSIF q.subject_kind = 'design' THEN
    UPDATE sdlc.designs  SET status = new_status WHERE id = q.subject_id RETURNING version INTO v;
  ELSIF q.subject_kind = 'backlog' THEN
    UPDATE sdlc.backlogs SET status = new_status WHERE id = q.subject_id RETURNING version INTO v;
  END IF;
  INSERT INTO sdlc.approvals (token, jira_key, subject_kind, subject_id, version, decision, actor, actor_role, notes)
  VALUES (q.token, q.jira_key, q.subject_kind, q.subject_id, v, dec, trim(j->>'actor'),
          nullif(trim(j->>'actor_role'), ''), nullif(trim(j->>'notes'), ''));
  UPDATE sdlc.approval_requests SET status = 'decided', decided_at = now() WHERE token = q.token;
  UPDATE sdlc.stories SET status = CASE dec WHEN 'rejected' THEN 'cancelled' ELSE 'running' END WHERE jira_key = q.jira_key;
  RETURN jsonb_build_object('key', q.jira_key, 'subject_kind', q.subject_kind, 'subject_id', q.subject_id,
                            'version', v, 'decision', dec, 'actor', trim(j->>'actor'), 'notes', j->>'notes',
                            'settings', sdlc.get_settings());
END $$;

-- ---------------------------------------------------------------- Jira writes
-- j: {key, idempotency_key, kind, payload}. Returns the existing row if the key was seen before (retry-safe).
CREATE OR REPLACE FUNCTION begin_jira_write(j jsonb) RETURNS jsonb LANGUAGE plpgsql AS $$
DECLARE w sdlc.jira_writes; mode text := (SELECT value FROM sdlc.settings WHERE key = 'jira_write_mode');
BEGIN
  INSERT INTO sdlc.jira_writes (idempotency_key, jira_key, kind, mode, payload, status)
  VALUES (j->>'idempotency_key', j->>'key', j->>'kind', coalesce(mode, 'dry_run'), j->'payload',
          CASE WHEN coalesce(mode, 'dry_run') = 'live' THEN 'pending' ELSE 'skipped' END)
  ON CONFLICT (idempotency_key) DO NOTHING;
  SELECT * INTO w FROM sdlc.jira_writes WHERE idempotency_key = j->>'idempotency_key';
  RETURN jsonb_build_object('id', w.id, 'mode', w.mode, 'status', w.status, 'result_key', w.result_key,
                            'should_send', w.mode = 'live' AND w.status IN ('pending','failed'));
END $$;

-- j: {id, status: done|failed, result_key?, error?}
CREATE OR REPLACE FUNCTION finish_jira_write(j jsonb) RETURNS jsonb LANGUAGE sql AS $$
  UPDATE sdlc.jira_writes SET status = j->>'status', result_key = coalesce(j->>'result_key', result_key),
         error = left(j->>'error', 4000)
   WHERE id = (j->>'id')::bigint
  RETURNING jsonb_build_object('id', id, 'status', status, 'result_key', result_key);
$$;
