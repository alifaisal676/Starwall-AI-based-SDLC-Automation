-- M3 (design) and M4 (backlog) functions + settings. Same style as 002: one jsonb in, one jsonb out.
SET search_path = sdlc;

INSERT INTO settings (key, value, description) VALUES
  ('specs_write_mode',   'dry_run',           'dry_run = render spec docs but do not call specs_writer; live = commit approved designs to sw-specs'),
  ('story_points_field', 'customfield_10016', 'Jira field id of "Story point estimate"'),
  ('jira_link_type',     'Relates',           'Link type between a created task and its story'),
  ('figma_file_key',     '',                  'Starwall Figma file key (sections named by story code, e.g. PT-01); empty = no Figma input')
ON CONFLICT (key) DO NOTHING;

-- Everything M3 needs to (re)generate a design. j: {key, revise?, subject_id? (the design that was sent back), notes?}
CREATE OR REPLACE FUNCTION design_context(j jsonb) RETURNS jsonb LANGUAGE plpgsql STABLE AS $$
DECLARE a sdlc.analyses; s sdlc.stories; prev sdlc.designs;
BEGIN
  SELECT * INTO s FROM sdlc.stories WHERE jira_key = j->>'key';
  SELECT * INTO a FROM sdlc.analyses WHERE jira_key = j->>'key' AND status = 'approved' ORDER BY version DESC LIMIT 1;
  IF a.id IS NULL THEN RAISE EXCEPTION 'No approved analysis for %', j->>'key'; END IF;
  IF coalesce((j->>'revise')::boolean, false) THEN
    SELECT * INTO prev FROM sdlc.designs WHERE id = (j->>'subject_id')::bigint;
  END IF;
  RETURN jsonb_build_object(
    'key', s.jira_key, 'title', s.title, 'snapshot', s.jira_snapshot, 'analysis_id', a.id,
    'analysis', a.analysis, 'code_findings', a.code_findings, 'repos', to_jsonb(s.repos),
    'previous_design', CASE WHEN prev.id IS NULL THEN '{}'::jsonb ELSE prev.design END,
    'reviewer_notes', CASE WHEN prev.id IS NULL THEN '' ELSE coalesce(j->>'notes', '') END,
    'settings', sdlc.get_settings());
END $$;

-- j: {key, analysis_id, repos[], response (/generate-design), figma_text, reviewer_notes, execution}
CREATE OR REPLACE FUNCTION save_design(j jsonb) RETURNS jsonb LANGUAGE plpgsql AS $$
DECLARE rid bigint; v int; did bigint; t uuid;
BEGIN
  rid := sdlc.log_run(j || '{"step":"design"}');
  UPDATE sdlc.designs SET status = 'superseded' WHERE jira_key = j->>'key' AND status = 'pending';
  SELECT coalesce(max(version), 0) + 1 INTO v FROM sdlc.designs WHERE jira_key = j->>'key';
  INSERT INTO sdlc.designs (jira_key, version, analysis_id, repos, design, warnings, figma_text, reviewer_notes, run_id)
  VALUES (j->>'key', v, (j->>'analysis_id')::bigint,
          ARRAY(SELECT jsonb_array_elements_text(coalesce(j->'repos', '[]'))),
          j->'response'->'design', coalesce(j->'response'->'warnings', '[]'),
          nullif(j->>'figma_text', ''), nullif(j->>'reviewer_notes', ''), rid)
  RETURNING id INTO did;
  t := sdlc.open_approval(j->>'key', 'design', did);
  UPDATE sdlc.stories SET stage = 'design', status = 'waiting_approval' WHERE jira_key = j->>'key';
  RETURN jsonb_build_object('design_id', did, 'version', v, 'token', t, 'run_id', rid);
END $$;

-- j: {design_id, folder?, commit?, url?}
CREATE OR REPLACE FUNCTION save_specs_result(j jsonb) RETURNS jsonb LANGUAGE sql AS $$
  UPDATE sdlc.designs SET specs_folder = j->>'folder', specs_commit = j->>'commit', specs_url = j->>'url'
   WHERE id = (j->>'design_id')::bigint
  RETURNING jsonb_build_object('design_id', id, 'folder', specs_folder, 'url', specs_url);
$$;

-- Everything M4 needs. j: {key, revise?, subject_id? (the backlog sent back), notes?}
CREATE OR REPLACE FUNCTION backlog_context(j jsonb) RETURNS jsonb LANGUAGE plpgsql STABLE AS $$
DECLARE d sdlc.designs; s sdlc.stories; prev sdlc.backlogs;
BEGIN
  SELECT * INTO s FROM sdlc.stories WHERE jira_key = j->>'key';
  SELECT * INTO d FROM sdlc.designs WHERE jira_key = j->>'key' AND status = 'approved' ORDER BY version DESC LIMIT 1;
  IF d.id IS NULL THEN RAISE EXCEPTION 'No approved design for %', j->>'key'; END IF;
  IF coalesce((j->>'revise')::boolean, false) THEN
    SELECT * INTO prev FROM sdlc.backlogs WHERE id = (j->>'subject_id')::bigint;
  END IF;
  RETURN jsonb_build_object(
    'key', s.jira_key, 'title', s.title, 'snapshot', s.jira_snapshot, 'design_id', d.id, 'design_version', d.version,
    'design', d.design, 'repos', to_jsonb(d.repos), 'figma_text', coalesce(d.figma_text, ''),
    'specs_folder', d.specs_folder, 'specs_url', d.specs_url, 'specs_commit', d.specs_commit,
    'previous_backlog', CASE WHEN prev.id IS NULL THEN '{}'::jsonb ELSE prev.backlog END,
    'reviewer_notes', CASE WHEN prev.id IS NULL THEN '' ELSE coalesce(j->>'notes', '') END,
    'settings', sdlc.get_settings());
END $$;

-- j: {key, design_id, response (/generate-backlog), reviewer_notes, execution}
CREATE OR REPLACE FUNCTION save_backlog(j jsonb) RETURNS jsonb LANGUAGE plpgsql AS $$
DECLARE rid bigint; v int; bid bigint; t uuid;
BEGIN
  rid := sdlc.log_run(j || '{"step":"backlog"}');
  UPDATE sdlc.backlogs SET status = 'superseded' WHERE jira_key = j->>'key' AND status = 'pending';
  SELECT coalesce(max(version), 0) + 1 INTO v FROM sdlc.backlogs WHERE jira_key = j->>'key';
  INSERT INTO sdlc.backlogs (jira_key, version, design_id, backlog, warnings, reviewer_notes, run_id)
  VALUES (j->>'key', v, (j->>'design_id')::bigint, j->'response'->'backlog',
          coalesce(j->'response'->'warnings', '[]'), nullif(j->>'reviewer_notes', ''), rid)
  RETURNING id INTO bid;
  t := sdlc.open_approval(j->>'key', 'backlog', bid);
  UPDATE sdlc.stories SET stage = 'backlog', status = 'waiting_approval' WHERE jira_key = j->>'key';
  RETURN jsonb_build_object('backlog_id', bid, 'version', v, 'token', t, 'run_id', rid);
END $$;

-- The approved backlog + its design, for creating the Jira tasks. j: {subject_id}
CREATE OR REPLACE FUNCTION publish_backlog_context(j jsonb) RETURNS jsonb LANGUAGE sql STABLE AS $$
  SELECT jsonb_build_object('backlog_id', b.id, 'version', b.version, 'backlog', b.backlog, 'key', b.jira_key,
         'title', s.title, 'design_version', d.version, 'specs_folder', d.specs_folder, 'specs_url', d.specs_url,
         'specs_commit', d.specs_commit, 'settings', sdlc.get_settings())
    FROM sdlc.backlogs b JOIN sdlc.designs d ON d.id = b.design_id JOIN sdlc.stories s ON s.jira_key = b.jira_key
   WHERE b.id = (j->>'subject_id')::bigint AND b.status = 'approved';
$$;

CREATE OR REPLACE FUNCTION mark_story(p_key text, p_stage text, p_status text) RETURNS void LANGUAGE sql AS $$
  UPDATE sdlc.stories SET stage = p_stage, status = p_status WHERE jira_key = p_key;
$$;
