-- 005: the M1 gate needs answers to the analysis questions (2026-12-28)
--  * Approving an analysis is refused until every question has an answer or is ticked "the AI may decide".
--    The check is here in the database, so no page or script can skip it.
--  * Answers are stored on the analysis and in the (append-only) approval row: who answered, when, which version.
--  * design_context() hands the answers to M3 as binding team decisions, so the design does not guess them.
--  * On "Revise", any answers given are added to the reviewer notes for the next analysis version.
-- Apply by hand on an existing database:
--   docker compose exec -T postgres psql -U sdlc_admin -d sdlc -v ON_ERROR_STOP=1 -f /schema/005_answers.sql
SET search_path = sdlc;

ALTER TABLE analyses  ADD COLUMN IF NOT EXISTS answers jsonb NOT NULL DEFAULT '[]'::jsonb;  -- [{n, question, answer, ai_decides, by, at}]
ALTER TABLE approvals ADD COLUMN IF NOT EXISTS answers jsonb;                              -- same, as given with this decision

-- Read the answers for an analysis' questions from a review form post.
-- Form fields: answer_<i> (text) and ai_decides_<i> (checkbox, any value = ticked), i = 0-based question index.
-- Returns {answers: [{n, question, answer, ai_decides, by, at}], missing: [n, ...]} (n = 1-based, as shown on the page).
CREATE OR REPLACE FUNCTION collect_answers(p_questions jsonb, j jsonb) RETURNS jsonb LANGUAGE plpgsql STABLE AS $$
DECLARE i int := 0; q text; ans text; ai boolean; res jsonb := '[]'; missing jsonb := '[]';
BEGIN
  FOR q IN SELECT jsonb_array_elements_text(coalesce(p_questions, '[]')) LOOP
    ans := left(trim(coalesce(j->>('answer_' || i), '')), 4000);
    ai  := coalesce(j->>('ai_decides_' || i), '') <> '' AND ans = '';   -- a written answer wins over the tick
    IF ans = '' AND NOT ai THEN
      missing := missing || to_jsonb(i + 1);
    END IF;
    IF ans <> '' OR ai THEN
      res := res || jsonb_build_object('n', i + 1, 'question', q, 'answer', nullif(ans, ''), 'ai_decides', ai,
                                       'by', trim(coalesce(j->>'actor', '')), 'at', now());
    END IF;
    i := i + 1;
  END LOOP;
  RETURN jsonb_build_object('answers', res, 'missing', missing);
END $$;

-- j: {token, decision: approved|rejected|revise, actor, actor_role, notes, answer_<i>, ai_decides_<i>}
CREATE OR REPLACE FUNCTION record_decision(j jsonb) RETURNS jsonb LANGUAGE plpgsql AS $$
DECLARE q sdlc.approval_requests; v int; new_status text; dec text := j->>'decision';
        v_notes text := nullif(trim(coalesce(j->>'notes', '')), ''); got jsonb; v_answers jsonb; qa text;
BEGIN
  IF dec NOT IN ('approved','rejected','revise') THEN RETURN jsonb_build_object('error', 'Unknown decision'); END IF;
  IF coalesce(trim(j->>'actor'), '') = '' THEN RETURN jsonb_build_object('error', 'Please enter your name'); END IF;
  BEGIN
    SELECT * INTO q FROM sdlc.approval_requests WHERE token = (j->>'token')::uuid FOR UPDATE;
  EXCEPTION WHEN invalid_text_representation THEN RETURN jsonb_build_object('error', 'Invalid link');
  END;
  IF q.token IS NULL THEN RETURN jsonb_build_object('error', 'Unknown link'); END IF;
  IF q.status <> 'open' THEN RETURN jsonb_build_object('error', 'This review was already decided or replaced by a newer version'); END IF;

  IF q.subject_kind = 'analysis' THEN
    got := sdlc.collect_answers((SELECT analysis->'questions' FROM sdlc.analyses WHERE id = q.subject_id), j);
    v_answers := got->'answers';
    IF dec = 'approved' AND jsonb_array_length(got->'missing') > 0 THEN
      RETURN jsonb_build_object('error', format(
        'Not saved: question %s still has no answer. Write an answer, or tick "Not important, the AI may decide". The design uses these answers instead of guessing.',
        (SELECT string_agg(x, ', ') FROM jsonb_array_elements_text(got->'missing') x)));
    END IF;
    IF dec = 'revise' AND jsonb_array_length(v_answers) > 0 THEN   -- answers become part of the notes for the next version
      SELECT string_agg(format('%s. %s -> %s', a->>'n', a->>'question',
                               coalesce(a->>'answer', '(not important, decide yourself)')), E'\n' ORDER BY (a->>'n')::int)
        INTO qa FROM jsonb_array_elements(v_answers) a;
      v_notes := concat_ws(E'\n\n', v_notes, 'Answers to the questions:' || E'\n' || qa);
    END IF;
  END IF;
  IF dec = 'revise' AND v_notes IS NULL THEN
    RETURN jsonb_build_object('error', 'Please write what should change (reviewer notes)');
  END IF;

  new_status := CASE dec WHEN 'approved' THEN 'approved' ELSE 'rejected' END;
  IF q.subject_kind = 'analysis' THEN
    UPDATE sdlc.analyses SET status = new_status,
           answers = CASE WHEN dec = 'approved' THEN coalesce(v_answers, '[]') ELSE sdlc.analyses.answers END
     WHERE id = q.subject_id RETURNING version INTO v;
  ELSIF q.subject_kind = 'design' THEN
    UPDATE sdlc.designs  SET status = new_status WHERE id = q.subject_id RETURNING version INTO v;
  ELSIF q.subject_kind = 'backlog' THEN
    UPDATE sdlc.backlogs SET status = new_status WHERE id = q.subject_id RETURNING version INTO v;
  END IF;
  INSERT INTO sdlc.approvals (token, jira_key, subject_kind, subject_id, version, decision, actor, actor_role, notes, answers)
  VALUES (q.token, q.jira_key, q.subject_kind, q.subject_id, v, dec, trim(j->>'actor'),
          nullif(trim(j->>'actor_role'), ''), v_notes, nullif(v_answers, '[]'::jsonb));
  UPDATE sdlc.approval_requests SET status = 'decided', decided_at = now() WHERE token = q.token;
  UPDATE sdlc.stories SET status = CASE dec WHEN 'rejected' THEN 'cancelled' ELSE 'running' END WHERE jira_key = q.jira_key;
  RETURN jsonb_build_object('key', q.jira_key, 'subject_kind', q.subject_kind, 'subject_id', q.subject_id,
                            'version', v, 'decision', dec, 'actor', trim(j->>'actor'), 'notes', v_notes,
                            'settings', sdlc.get_settings());
END $$;

-- The analysis as M3 sees it: the reviewer's answers replace the open questions.
--  * answered questions -> decisions_from_team (binding)
--  * "AI may decide"    -> questions_left_to_ai (decide, and record the choice as an assumption)
-- Analyses approved before 005 have no answers and are passed on unchanged.
CREATE OR REPLACE FUNCTION analysis_for_design(a sdlc.analyses) RETURNS jsonb LANGUAGE sql STABLE AS $$
  SELECT CASE WHEN jsonb_array_length(coalesce(a.answers, '[]')) = 0 THEN a.analysis ELSE
    (a.analysis - 'questions') || jsonb_build_object(
      'decisions_from_team', (SELECT coalesce(jsonb_agg(jsonb_build_object('question', x->>'question', 'decision', x->>'answer',
                                     'decided_by', x->>'by') ORDER BY (x->>'n')::int), '[]')
                              FROM jsonb_array_elements(a.answers) x WHERE NOT (x->>'ai_decides')::boolean),
      'questions_left_to_ai', (SELECT coalesce(jsonb_agg(x->>'question' ORDER BY (x->>'n')::int), '[]')
                               FROM jsonb_array_elements(a.answers) x WHERE (x->>'ai_decides')::boolean),
      'how_to_use_the_answers', 'The questions of this analysis were answered by the team at the review. '
        || 'Each item in decisions_from_team is a BINDING decision: follow it exactly in the design, even if you would '
        || 'have chosen differently, and do not list it again as an open question or assumption. '
        || 'For questions_left_to_ai, choose the simplest option that fits the existing code and record each choice in assumptions.')
  END
$$;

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
    'analysis', sdlc.analysis_for_design(a), 'code_findings', a.code_findings, 'repos', to_jsonb(s.repos),
    'previous_design', CASE WHEN prev.id IS NULL THEN '{}'::jsonb ELSE prev.design END,
    'reviewer_notes', CASE WHEN prev.id IS NULL THEN '' ELSE coalesce(j->>'notes', '') END,
    'settings', sdlc.get_settings());
END $$;

-- Review page data: as before, plus the team's M1 answers on design and task-list reviews.
CREATE OR REPLACE FUNCTION get_review(p_token text) RETURNS jsonb LANGUAGE plpgsql STABLE AS $$
DECLARE q sdlc.approval_requests; art jsonb; st sdlc.stories; ans jsonb;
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
  ans := CASE q.subject_kind
    WHEN 'design'  THEN (SELECT a.answers FROM sdlc.analyses a WHERE a.id = (art->>'analysis_id')::bigint)
    WHEN 'backlog' THEN (SELECT a.answers FROM sdlc.analyses a JOIN sdlc.designs d ON d.analysis_id = a.id
                          WHERE d.id = (art->>'design_id')::bigint)
  END;
  RETURN jsonb_build_object(
    'token', q.token, 'status', q.status, 'subject_kind', q.subject_kind, 'subject_id', q.subject_id,
    'key', q.jira_key, 'title', st.title, 'story_repos', to_jsonb(st.repos), 'artifact', art,
    'team_answers', coalesce(ans, '[]'::jsonb),
    'history', (SELECT coalesce(jsonb_agg(jsonb_build_object('kind', subject_kind, 'version', version, 'decision', decision,
                  'actor', actor, 'notes', notes, 'at', decided_at) ORDER BY decided_at), '[]')
                FROM sdlc.approvals WHERE jira_key = q.jira_key),
    'settings', sdlc.get_settings());
END $$;
