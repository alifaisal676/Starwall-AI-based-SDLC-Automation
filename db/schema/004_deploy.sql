-- 004: deployment readiness (2026-12-22)
--  * Jira signal / catch-up: auto_start setting + claim_stories() so a story never starts twice
--  * M1 revise: analysis_revise_context() gives the previous analysis + notes for a new version
-- Apply by hand on an existing database:
--   docker compose exec -T postgres psql -U sdlc_admin -d sdlc -v ON_ERROR_STOP=1 -f /schema/004_deploy.sql
SET search_path = sdlc;

INSERT INTO settings (key, value, description) VALUES
  ('auto_start', 'false', 'true = stories with the trigger label start by themselves (Jira signal + 30-min catch-up). Keep false on laptops.'),
  ('auto_start_max', '3', 'Most stories the catch-up starts in one go (cost control)')
ON CONFLICT (key) DO NOTHING;

-- Claim stories for automatic runs. j: {stories: [{key, title}]}.
-- A story is claimed only if it was never seen, or its last run failed or was rejected; running, waiting
-- and finished stories are left alone. At most auto_start_max stories are claimed per call (cost control).
-- Returns {claimed: [keys], skipped: [{key, reason}]}. Claiming is atomic, so two signals can't start a story twice.
CREATE OR REPLACE FUNCTION claim_stories(j jsonb) RETURNS jsonb LANGUAGE plpgsql AS $$
DECLARE st jsonb; k text; got text; n int := 0; claimed jsonb := '[]'; skipped jsonb := '[]';
        lim int := greatest(1, least(20, coalesce(nullif((SELECT value FROM sdlc.settings WHERE key = 'auto_start_max'), '')::int, 3)));
BEGIN
  FOR st IN SELECT * FROM jsonb_array_elements(coalesce(j->'stories', '[]')) LOOP
    k := upper(trim(st->>'key'));
    IF k !~ '^[A-Z][A-Z0-9]+-[0-9]{1,7}$' THEN
      skipped := skipped || jsonb_build_object('key', k, 'reason', 'invalid key'); CONTINUE;
    END IF;
    IF n >= lim THEN
      skipped := skipped || jsonb_build_object('key', k, 'reason', 'limit reached, next catch-up'); CONTINUE;
    END IF;
    got := NULL;
    INSERT INTO sdlc.stories (jira_key, title, stage, status)
    VALUES (k, coalesce(nullif(st->>'title', ''), k), 'new', 'running')
    ON CONFLICT (jira_key) DO UPDATE SET stage = 'new', status = 'running'
      WHERE sdlc.stories.status IN ('failed', 'cancelled')
    RETURNING jira_key INTO got;
    IF got IS NULL THEN
      skipped := skipped || jsonb_build_object('key', k, 'reason', 'already ' || (SELECT status FROM sdlc.stories WHERE jira_key = k));
    ELSE
      claimed := claimed || to_jsonb(k); n := n + 1;
    END IF;
  END LOOP;
  RETURN jsonb_build_object('claimed', claimed, 'skipped', skipped);
END $$;

-- Everything needed to make a new analysis version after a reviewer asked for changes.
-- j: {key, subject_id (the analysis that was sent back), notes}
CREATE OR REPLACE FUNCTION analysis_revise_context(j jsonb) RETURNS jsonb LANGUAGE plpgsql STABLE AS $$
DECLARE a sdlc.analyses; s sdlc.stories;
BEGIN
  SELECT * INTO a FROM sdlc.analyses WHERE id = (j->>'subject_id')::bigint;
  IF a.id IS NULL THEN RAISE EXCEPTION 'Analysis % not found', j->>'subject_id'; END IF;
  SELECT * INTO s FROM sdlc.stories WHERE jira_key = a.jira_key;
  RETURN jsonb_build_object(
    'key', s.jira_key, 'title', s.title, 'snapshot', s.jira_snapshot,
    'previous_version', a.version, 'previous_analysis', a.analysis, 'code_findings', a.code_findings,
    'notes', coalesce(j->>'notes', ''), 'settings', sdlc.get_settings());
END $$;
