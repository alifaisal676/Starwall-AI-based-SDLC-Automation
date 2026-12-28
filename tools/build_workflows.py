"""Generate the n8n workflow JSON files for the M1–M4 rebuild into n8n/workflows/.

    python tools/build_workflows.py            # writes the files
Then import with:  docker compose exec n8n n8n import:workflow --separate --input=/backup/workflows/
(see scripts/deploy-workflows.ps1). Webhook paths (all POST unless noted, local only):
  /webhook/sw-m1            {key, provider?}         M1+M2: fetch story, choose repos, code finder, analysis -> review
  /webhook/sw-m1-publish    (internal)               after approval: Jira comment + label, then start M3
  GET /webhook/sw-review?token=..                    review page (approve / revise / reject)
  /webhook/sw-decide        (form post)              records the decision and dispatches the next step
  /webhook/sw-jira-write    (internal)               the ONLY place that writes to Jira; dry_run aware, idempotent
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from wf import Workflow, JIRA, LOCAL  # noqa: E402
from js_lib import ADF_TO_TEXT, ADF_BUILD, HTML, COMBINE_FINDINGS, TEAMS_CARD, FIGMA_TEXT  # noqa: E402
from wf import _id  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "n8n", "workflows")

# Every internal call between workflows goes through this helper body.
JW = "http://localhost:5678/webhook/sw-jira-write"


# =====================================================================================  SW-Errors
def errors():
    w = Workflow("swErrors0000001", "SW-Errors (alert to Teams)", error_workflow=None)
    w.add("On workflow error", "n8n-nodes-base.errorTrigger", 1, {}, (0, 0))
    w.code("Build alert", r"""
const e = $input.first().json;
const wfName = (e.workflow && e.workflow.name) || 'unknown workflow';
const msg = (e.execution && e.execution.error && e.execution.error.message) || 'unknown error';
const node = (e.execution && e.execution.lastNodeExecuted) || '';
const url = `${$env.N8N_EDITOR_URL || 'http://localhost:5678'}/workflow/${e.workflow && e.workflow.id}/executions/${e.execution && e.execution.id}`;
return [{ json: { card: { type: 'message', attachments: [{ contentType: 'application/vnd.microsoft.card.adaptive', content: {
  $schema: 'http://adaptivecards.io/schemas/adaptive-card.json', type: 'AdaptiveCard', version: '1.4',
  body: [
    { type: 'TextBlock', text: `⚠️ n8n workflow failed: ${wfName}`, weight: 'Bolder', wrap: true, color: 'Attention' },
    { type: 'TextBlock', text: `Step: ${node}\n\n${msg}`.slice(0, 1500), wrap: true },
  ],
  actions: [{ type: 'Action.OpenUrl', title: 'Open the execution (n8n editor)', url }],
} }] } } }];
""", (240, 0))
    w.http("Teams: alert", "POST", "={{ $env.TEAMS_WEBHOOK_URL }}", (480, 0), "JSON.stringify($json.card)",
           timeout=30000, on_error="continueRegularOutput")
    w.chain("On workflow error", "Build alert", "Teams: alert")
    return w


# =====================================================================================  SW-Jira write
def jira_write():
    w = Workflow("swJiraWrite0001", "SW-Jira write (dry-run aware, idempotent)")
    w.webhook("Write request", "sw-jira-write", (0, 0), respond="lastNode")
    w.sql("Begin write", "select sdlc.begin_jira_write($1::jsonb) as w",
          "[JSON.stringify($json.body)]", (220, 0))
    w.switch("Send to Jira?", "$json.w.should_send ? 1 : 0", 2, (440, 0))
    w.code("Not sent (dry run or done before)", r"""
const w = $('Begin write').first().json.w;
return [{ json: { ...w, sent: false, note: w.mode === 'dry_run' ? 'dry_run: recorded in sdlc.jira_writes, not sent' : 'already done before' } }];
""", (660, -120))
    w.http("Jira API call", "={{ $('Write request').first().json.body.payload.method }}",
           "={{ $env.JIRA_BASE_URL }}{{ $('Write request').first().json.body.payload.path }}", (660, 100),
           "JSON.stringify($('Write request').first().json.body.payload.body || {})", JIRA, 60000,
           on_error="continueRegularOutput", auth="httpBasicAuth")
    w.code("Read Jira answer", r"""
const j = $input.first().json || {};
const w = $('Begin write').first().json.w;
const failed = j.error !== undefined && !j.id && !j.key;
const resultKey = j.key || (j.id ? String(j.id) : null);
return [{ json: { id: w.id, status: failed ? 'failed' : 'done', result_key: resultKey,
                  error: failed ? JSON.stringify(j.error).slice(0, 3000) : null } }];
""", (880, 100))
    w.sql("Finish write", "select sdlc.finish_jira_write($1::jsonb) as r", "[JSON.stringify($json)]", (1100, 100))
    w.code("Result", r"""
const r = $input.first().json.r;
if (r.status === 'failed') throw new Error('Jira write failed: ' + JSON.stringify($('Read Jira answer').first().json.error));
return [{ json: { ...r, sent: true, mode: 'live' } }];
""", (1320, 100))
    w.chain("Write request", "Begin write", "Send to Jira?")
    w.link("Send to Jira?", "Not sent (dry run or done before)", 0)
    w.link("Send to Jira?", "Jira API call", 1)
    w.chain("Jira API call", "Read Jira answer", "Finish write", "Result")
    return w


# =====================================================================================  SW-M1
M1_PARSE = ADF_TO_TEXT + r"""
const issue = $input.first().json;
const settings = $('Load settings').first().json.s;
const input = $('Check input').first().json;
const f = issue.fields || {};
const type = (f.issuetype || {}).name || '';
const allowed = String(settings.trigger_issue_types || 'Story').split(',').map(s => s.trim().toLowerCase());
if (!allowed.includes(type.toLowerCase())) throw new Error(`${issue.key} is a ${type}; only ${allowed.join('/')} are processed`);

const description = adfToText(f.description || {}).replace(/\n{3,}/g, '\n\n').trim();
// Acceptance criteria live inside the description ("# 4. Acceptance criteria"); take that section.
function section(text, re) {
  const lines = text.split('\n'); let start = -1, level = 0;
  for (let i = 0; i < lines.length; i++) {
    const m = lines[i].match(/^(#+)\s*(.*)$/);
    if (start < 0 && m && re.test(m[2])) { start = i + 1; level = m[1].length; continue; }
    if (start >= 0 && m && m[1].length <= level) return lines.slice(start, i).join('\n').trim();
  }
  return start >= 0 ? lines.slice(start).join('\n').trim() : '';
}
const acceptance = section(description, /^(\d+\.\s*)?acceptance criteria/i);
const figma = [...new Set((description.match(/https?:\/\/(?:www\.)?figma\.com\/[^\s>)\]|]+/g) || []))];
const code = (f.summary.match(/^([A-Z]{2,4}-\d{1,3})\s*:/) || [])[1] || '';
const labels = f.labels || [];
const sprint = labels.find(l => /^(january|february|march|april|may|june|july|august|september|october|november|december)$/i.test(l)) || null;
return [{ json: {
  key: issue.key, title: f.summary, description, acceptance_criteria: acceptance,
  labels, components: (f.components || []).map(c => c.name), issue_type: type, status: (f.status || {}).name,
  story_code: code, figma_links: figma, sprint_label: sprint, provider: input.provider,
} }];
"""

M1_PAIR = r"""
const reqs = $('One item per repo').all();
return $input.all().map((it, i) => {
  const j = it.json || {}; const req = reqs[i].json;
  const failed = j.error !== undefined || !j.commit;
  let err = null;
  if (failed) err = typeof j.error === 'string' ? j.error : ((j.error && (j.error.message || j.error.description)) || JSON.stringify(j).slice(0, 500));
  return { json: { key: req.key, repo: req.repo, status: failed ? 'error' : 'ok', response: failed ? null : j,
                   error: err, execution: $execution.id } };
});
"""

M1_TEAMS = r"""
const s = $('Load settings').first().json.s;
if (String(s.teams_notify) !== 'true') return [];
const p = $('Parse story').first().json;
const res = $('Gateway: analyze requirement').first().json;
const a = res.analysis; const saved = $('Save analysis').first().json.r;
const cf = $('Combine findings').first().json.code_findings;
const review = `${$env.N8N_PUBLIC_URL}/webhook/sw-review?token=${saved.token}`;
const jira = `${$env.JIRA_BASE_URL}/browse/${p.key}`;
const ready = { ready: 'Ready', needs_clarification: 'Needs clarification', not_ready: 'Not ready' }[a.readiness] || a.readiness;
const card = { type: 'message', attachments: [{ contentType: 'application/vnd.microsoft.card.adaptive', content: {
  $schema: 'http://adaptivecards.io/schemas/adaptive-card.json', type: 'AdaptiveCard', version: '1.4',
  body: [
    { type: 'TextBlock', text: `M1 analysis ready for review: ${p.key}`, weight: 'Bolder', size: 'Medium', wrap: true },
    { type: 'TextBlock', text: p.title, wrap: true, isSubtle: true },
    { type: 'FactSet', facts: [
      { title: 'Readiness', value: ready },
      { title: 'Repos', value: cf.repos.map(r => r.repo + (r.status === 'ok' ? '' : ' (search failed)')).join(', ') || 'none' },
      { title: 'Relevant files', value: String(cf.relevant_files.length) },
      { title: 'Questions', value: String((a.questions || []).length) },
      { title: 'Version', value: 'v' + saved.version },
    ] },
    { type: 'TextBlock', text: a.summary, wrap: true },
    ...((a.questions || []).length ? [
      { type: 'TextBlock', text: `Please answer these ${a.questions.length} questions on the review page (needed to approve; ask the PO or tech lead):`, weight: 'Bolder', wrap: true, spacing: 'Medium' },
      { type: 'TextBlock', text: a.questions.map((q, i) => `${i + 1}. ${q}`).join('\n\n'), wrap: true },
    ] : []),
  ],
  actions: [
    { type: 'Action.OpenUrl', title: 'Answer and approve', url: review },
    { type: 'Action.OpenUrl', title: 'Open in Jira', url: jira },
  ],
} }] };
return [{ json: { card } }];
"""

M1_REVISE_TEAMS = TEAMS_CARD + r"""
const c = $('Revise context').first().json.c;
if (String(c.settings.teams_notify) !== 'true') return [];
const a = $('Gateway: analyze again').first().json.analysis;
const saved = $('Save new analysis').first().json.r;
const card = teamsCard(`M1 analysis revised, ready for review: ${c.key} (v${saved.version})`, c.title, [
  ['Readiness', a.readiness], ['Questions', (a.questions || []).length], ['Revision', `v${c.previous_version} → v${saved.version}, with reviewer notes`],
], a.summary, `${$env.N8N_PUBLIC_URL}/webhook/sw-review?token=${saved.token}`, `${$env.JIRA_BASE_URL}/browse/${c.key}`);
return [{ json: { card } }];
"""

M1_COMMENT = ADF_BUILD + r"""
const row = $input.first().json;
const a = row.a.analysis, cf = row.a.code_findings || {}, key = row.a.jira_key;
const ev = $('Publish request').first().json.body;
const base = $env.JIRA_BASE_URL;
const ready = { ready: 'Ready', needs_clarification: 'Needs clarification', not_ready: 'Not ready' }[a.readiness] || a.readiness;
const repos = cf.repos || [];
const okRepos = repos.filter(r => r.status === 'ok');
const pins = okRepos.map(r => `${r.repo}@${String(r.commit || '').slice(0, 7)}`).join(', ');
const blocks = [
  H(2, ['AI requirement analysis – ', card(`${base}/browse/${key}`)]),
  P([strong('Readiness: '), ready]),
  H(3, 'Summary'), P(a.summary),
  H(3, 'Repositories'),
  repos.length ? UL(repos.map(r => [`${r.repo} (branch ${r.branch || '?'}) - `,
     cf.source === 'jira' ? 'chosen in Jira' : 'chosen by AI, please check', `: ${r.reason || ''}`,
     r.status === 'ok' ? '' : ` (code search failed: ${r.error})`])) : P('None.'),
  H(3, `Relevant code${pins ? ' (' + pins + ')' : ''}`),
  ...okRepos.filter(r => r.summary).map(r => P([strong(`[${r.repo}] `), r.summary])),
  (cf.relevant_files || []).length ? UL(cf.relevant_files.map(f => [`[${f.repo}] `, codeT(f.path),
     ` (lines ${f.lines || '?'}) – ${f.role || 'file'}, ${f.confidence || 'high'} confidence: ${f.reason || ''}`])) : P('No relevant files were confirmed.'),
  H(3, 'Not found in the code / unknowns'), listOrNone(cf.unknowns),
  H(3, 'Unclear or missing in the ticket'), listOrNone(a.ambiguities),
  H(3, 'Suggested acceptance criteria'), listOrNone(a.proposed_acceptance_criteria),
  H(3, 'Risks'), listOrNone(a.risks),
  H(3, 'Questions and the team\'s answers'),
  listOrNone((a.questions || []).map((q, i) => {
    const g = (row.a.answers || []).find(x => x.n === i + 1);
    return g ? `${q} → ${g.ai_decides ? 'not important, left to the design' : g.answer} (${g.by})` : q;
  })),
  RULE,
  P(`Draft generated by AI (${row.model || 'unknown model'}). Reviewed and approved by ${ev.actor}.` +
    (pins ? ` Code references are from ${okRepos.map(r => r.repo).join(', ')} at ${pins}.` : '')),
];
const doc = DOC(blocks);
const v = row.a.version;
return [{ json: {
  comment: { key, kind: 'comment', idempotency_key: `${key}:m1:analysis-v${v}:comment`,
             payload: { method: 'POST', path: `/rest/api/3/issue/${key}/comment`, body: { body: doc } } },
  labels: { key, kind: 'label', idempotency_key: `${key}:m1:analysis-v${v}:labels`,
            payload: { method: 'PUT', path: `/rest/api/3/issue/${key}`,
                       body: { update: { labels: [{ add: row.settings.done_label }, { remove: row.settings.trigger_label }] } } } },
  next: { key },
} }];
"""


def m1():
    w = Workflow("swM1Analysis001", "SW-M1 Requirement analysis (M1 + M2 code search)")
    # ---- run: story -> repos -> code finder -> analysis -> review request
    w.webhook("Start (POST sw-m1)", "sw-m1", (0, 0))
    w.code("Check input", r"""
const b = $input.first().json.body || {};
const key = String(b.key || '').trim().toUpperCase();
if (!/^[A-Z][A-Z0-9]+-\d{1,7}$/.test(key)) throw new Error(`Invalid story key '${key}'`);
// optional, for re-running old stories: pin = { "<repo>": "<commit sha>" } reads that commit instead of the branch head
const pin = {};
for (const [repo, sha] of Object.entries(b.pin || {})) {
  if (!/^[0-9a-f]{40}$/i.test(String(sha))) throw new Error(`pin for ${repo} must be the full 40-character commit id (CodeCommit does not accept short ids)`);
  pin[repo] = String(sha);
}
// optional, for tests: read CLAUDE.md/context.md from another branch than the code ('latest' = today's working branch)
const docs_branch = /^[A-Za-z0-9._\/-]{1,100}$/.test(String(b.docs_branch || '')) ? String(b.docs_branch) : '';
return [{ json: { key, provider: String(b.provider || ''), pin, docs_branch } }];
""", (200, 0))
    w.sql("Load settings", "select sdlc.get_settings() as s", "[]", (400, 0))
    w.http("Jira: get story", "GET",
           "={{ $env.JIRA_BASE_URL }}/rest/api/3/issue/{{ $('Check input').first().json.key }}"
           "?fields=summary,description,labels,components,issuetype,status", (600, 0),
           creds=JIRA, timeout=60000, auth="httpBasicAuth")
    w.code("Parse story", M1_PARSE, (800, 0))
    w.sql("Save story", "select sdlc.save_story($1::jsonb) as r",
          "[JSON.stringify({ key: $json.key, title: $json.title, sprint_label: $json.sprint_label, snapshot: $json })]",
          (1000, 0))
    w.gateway("Gateway: choose repos", "/choose-repos",
              "JSON.stringify({ key: $('Parse story').first().json.key, title: $('Parse story').first().json.title, "
              "description: $('Parse story').first().json.description, labels: $('Parse story').first().json.labels, "
              "components: $('Parse story').first().json.components, provider: $('Parse story').first().json.provider })",
              (1200, 0), timeout=180000)
    w.sql("Save repo choice", "select sdlc.save_repo_choice($1::jsonb) as r",
          "[JSON.stringify({ key: $('Parse story').first().json.key, response: $json, status: 'ok', execution: $execution.id })]",
          (1400, 0))
    w.code("One item per repo", r"""
const p = $('Parse story').first().json;
const choice = $('Gateway: choose repos').first().json;
if (!(choice.repos || []).length && !Object.keys($('Check input').first().json.pin || {}).length) throw new Error('No repository was chosen for ' + p.key);
const pin = $('Check input').first().json.pin || {};
// re-run on old code: search exactly the pinned repos at the pinned commits (the AI choice is still saved for comparison)
const repos = Object.keys(pin).length ? Object.keys(pin) : choice.repos.map(r => r.repo);
const docs_branch = $('Check input').first().json.docs_branch || '';
return repos.map(repo => ({ json: { key: p.key, repo, branch: pin[repo] || '', docs_branch, title: p.title, description: p.description } }));
""", (1600, 0))
    w.http("Code finder (Lambda, per repo)", "POST", "={{ $env.CODE_FINDER_URL }}", (1800, 0),
           "JSON.stringify({ repo: $json.repo, branch: $json.branch, docs_branch: $json.docs_branch || undefined, key: $json.key, title: $json.title, description: $json.description })",
           {"httpHeaderAuth": {"id": "swGatewayKey001", "name": "Gateway API key"}}, 330000,
           on_error="continueRegularOutput", auth="httpHeaderAuth")
    w.code("Pair results with repos", M1_PAIR, (2000, 0))
    w.sql("Save findings", "select sdlc.save_findings($1::jsonb) as r", "[JSON.stringify($json)]", (2200, 0),
          per_item=True)
    w.code("Combine findings", COMBINE_FINDINGS + r"""
const choice = $('Gateway: choose repos').first().json;
const results = $('Pair results with repos').all().map(i => i.json);
if (!results.some(r => r.status === 'ok')) throw new Error('Code search failed for every repository: ' + results.map(r => r.error).join(' | '));
return [{ json: { code_findings: combineFindings(choice, results) } }];
""", (2400, 0))
    w.gateway("Gateway: analyze requirement", "/analyze-requirement",
              "JSON.stringify({ key: $('Parse story').first().json.key, title: $('Parse story').first().json.title, "
              "description: $('Parse story').first().json.description, "
              "acceptance_criteria: $('Parse story').first().json.acceptance_criteria, "
              "code_findings: $json.code_findings, provider: $('Parse story').first().json.provider })",
              (2600, 0), retry=True)
    w.sql("Save analysis", "select sdlc.save_analysis($1::jsonb) as r",
          "[JSON.stringify({ key: $('Parse story').first().json.key, response: $json, status: 'ok', "
          "code_findings: $('Combine findings').first().json.code_findings, execution: $execution.id })]",
          (2800, 0))
    w.code("Teams message", M1_TEAMS, (3000, 0))
    w.http("Teams: ask for review", "POST", "={{ $env.TEAMS_WEBHOOK_URL }}", (3200, 0),
           "JSON.stringify($json.card)", timeout=30000, on_error="continueRegularOutput")
    w.chain("Start (POST sw-m1)", "Check input", "Load settings", "Jira: get story", "Parse story", "Save story",
            "Gateway: choose repos", "Save repo choice", "One item per repo", "Code finder (Lambda, per repo)",
            "Pair results with repos", "Save findings", "Combine findings", "Gateway: analyze requirement",
            "Save analysis", "Teams message", "Teams: ask for review")

    # ---- publish: after the analysis is approved
    y = 400
    w.webhook("Publish request", "sw-m1-publish", (0, y))
    w.sql("Load approved analysis",
          "select to_jsonb(a) as a, (select model from sdlc.runs where id = a.run_id) as model, "
          "sdlc.get_settings() as settings from sdlc.analyses a where a.id = $1 and a.status = 'approved'",
          "[ $json.body.subject_id ]", (200, y))
    w.code("Build Jira comment", M1_COMMENT, (400, y))
    w.http("Post comment (via Jira writer)", "POST", JW, (600, y), "JSON.stringify($json.comment)", timeout=90000)
    w.http("Swap labels (via Jira writer)", "POST", JW, (800, y),
           "JSON.stringify($('Build Jira comment').first().json.labels)", timeout=90000)
    w.http("Start M3 design", "POST", f"{LOCAL}/sw-m3", (1000, y),
           "JSON.stringify($('Build Jira comment').first().json.next)", timeout=30000, on_error="continueRegularOutput")
    w.chain("Publish request", "Load approved analysis", "Build Jira comment", "Post comment (via Jira writer)",
            "Swap labels (via Jira writer)", "Start M3 design")

    # ---- revise: the reviewer sent the analysis back with notes -> new version (same code findings, no new search)
    y = 700
    w.webhook("Revise request", "sw-m1-revise", (0, y))
    w.sql("Revise context", "select sdlc.analysis_revise_context($1::jsonb) as c", "[JSON.stringify($json.body)]", (200, y))
    w.gateway("Gateway: analyze again", "/analyze-requirement",
              "JSON.stringify({ key: $json.c.key, title: $json.c.title, "
              "description: ($json.c.snapshot.description || '') + '\\n\\n---\\nREVIEWER NOTES on analysis v' + "
              "$json.c.previous_version + ' (a reviewer sent it back; address every point):\\n' + $json.c.notes + "
              "'\\n\\nPrevious analysis summary: ' + (($json.c.previous_analysis || {}).summary || ''), "
              "acceptance_criteria: $json.c.snapshot.acceptance_criteria || '', code_findings: $json.c.code_findings, "
              "provider: $json.c.snapshot.provider || '' })", (400, y), retry=True)
    w.sql("Save new analysis", "select sdlc.save_analysis($1::jsonb) as r",
          "[JSON.stringify({ key: $('Revise context').first().json.c.key, response: $json, status: 'ok', "
          "code_findings: $('Revise context').first().json.c.code_findings, execution: $execution.id })]", (600, y))
    w.code("Teams message (revision)", M1_REVISE_TEAMS, (800, y))
    w.http("Teams: ask for review again", "POST", "={{ $env.TEAMS_WEBHOOK_URL }}", (1000, y),
           "JSON.stringify($json.card)", timeout=30000, on_error="continueRegularOutput")
    w.chain("Revise request", "Revise context", "Gateway: analyze again", "Save new analysis",
            "Teams message (revision)", "Teams: ask for review again")
    return w


# =====================================================================================  SW-Review
REVIEW_RENDER = HTML + r"""
const r = $input.first().json.r || {};
if (r.error) return [{ json: { html: page('Review', `<h1>${esc(r.error)}</h1>`) } }];
const art = r.artifact || {};
const jira = `${$env.JIRA_BASE_URL}/browse/${r.key}`;
const kindName = { analysis: 'Requirement analysis (M1)', design: 'System design (M3)', backlog: 'Task list (M4)', repo_choice: 'Repository choice' }[r.subject_kind];
let body = `<h1>${esc(r.key)} · ${esc(r.title)}</h1>
<p class="muted">${esc(kindName)} · version ${esc(art.version || '-')} · <a href="${jira}" target="_blank">open in Jira</a>
 · Jira write mode: <b>${esc(r.settings.jira_write_mode)}</b></p>`;

function findingsHtml(cf) {
  if (!cf || !cf.repos) return '';
  let h = '<h2>Repositories and code found</h2>';
  for (const repo of cf.repos) {
    h += `<div class="card"><h3>${esc(repo.repo)} <span class="muted">(${esc(repo.branch || '')}@${esc(String(repo.commit || '').slice(0, 7))})</span></h3>
      <p class="muted">${cf.source === 'jira' ? 'Chosen in Jira' : 'Chosen by AI'}${repo.confidence ? ' · ' + esc(repo.confidence) + ' confidence' : ''}: ${esc(repo.reason)}</p>
      ${repo.status === 'ok' ? `<p>${esc(repo.summary)}</p>` : `<p class="warn card">Code search failed: ${esc(repo.error)}</p>`}`;
    const files = (cf.relevant_files || []).filter(f => f.repo === repo.repo);
    if (files.length) h += '<table><tr><th>File</th><th>Lines</th><th>Why</th></tr>' + files.map(f =>
      `<tr><td><code>${esc(f.path)}</code><br><span class="muted">${esc(f.role)} · ${esc(f.confidence)}</span></td><td>${esc(f.lines)}</td><td>${esc(f.reason)}</td></tr>`).join('') + '</table>';
    h += '</div>';
  }
  h += '<h3>Not found / unknowns</h3>' + list(cf.unknowns);
  return h;
}

function teamAnswers(ans) {
  if (!(ans || []).length) return '';
  return '<h2>Decisions from the analysis review (the design must follow these)</h2>' + list(ans.map(x =>
    `${x.question} → ${x.ai_decides ? 'not important, the AI may decide' : x.answer} (${x.by})`));
}

if (r.subject_kind === 'analysis') {
  const a = art.analysis || {};
  body += `<div class="card"><span class="badge ${esc(a.readiness)}">${esc(a.readiness)}</span><p>${esc(a.summary)}</p></div>`;
  const qs = a.questions || [];
  if (qs.length && r.status === 'open') {
    body += `<h2>Questions to answer before approval (${qs.length})</h2>
<p class="muted">The design (M3) uses your answers as decisions, so it does not have to guess. Answer every question, or tick
"Not important, the AI may decide". Ask the product owner or tech lead if you don't know the answer. Answers are only needed to <b>Approve</b>.</p>`;
    body += qs.map((q, i) => `<div class="q" id="q${i}"><p>${i + 1}. ${esc(q)}</p>
<textarea form="decide" name="answer_${i}" placeholder="Answer (who decided it, if it was not you)"></textarea>
<label class="tick"><input type="checkbox" form="decide" name="ai_decides_${i}"> Not important, the AI may decide</label></div>`).join('');
  } else if (qs.length) {
    const given = art.answers || [];
    body += '<h2>Questions and answers</h2>' + list(qs.map((q, i) => {
      const g = given.find(x => x.n === i + 1);
      return `${q} → ${g ? (g.ai_decides ? 'the AI may decide' : g.answer) + ' (' + g.by + ')' : 'not answered'}`;
    }));
  }
  body += '<h2>Unclear or missing in the ticket</h2>' + list(a.ambiguities);
  body += '<h2>Suggested acceptance criteria</h2>' + list(a.proposed_acceptance_criteria);
  body += '<h2>Risks</h2>' + list(a.risks);
  body += findingsHtml(art.code_findings);
} else if (r.subject_kind === 'design') {
  const d = art.design || {};
  body += `<div class="card"><p>${esc(d.overview)}</p></div>`;
  body += teamAnswers(r.team_answers);
  if ((art.warnings || []).length) body += '<div class="card warn"><b>Checks</b>' + list(art.warnings) + '</div>';
  body += '<h2>Scope</h2><h3>In</h3>' + list(d.scope_in) + '<h3>Out</h3>' + list(d.scope_out);
  body += '<h2>Acceptance criteria</h2>' + list(d.acceptance_criteria);
  body += '<h2>Files</h2><table><tr><th>Repo</th><th>File</th><th>Change</th><th>What</th></tr>' + (d.changes || []).map(c =>
    `<tr><td>${esc(c.repo)}</td><td><code>${esc(c.path)}</code></td><td>${esc(c.change)}</td><td>${esc(c.description)}</td></tr>`).join('') + '</table>';
  body += '<h2>Implementation steps</h2>' + list(d.implementation_steps);
  body += '<h2>API contracts</h2>' + ((d.api_contracts || []).length ? '<table><tr><th>Endpoint</th><th>Auth</th><th>Request → Response</th><th>Errors</th></tr>' +
    d.api_contracts.map(c => `<tr><td><code>${esc(c.method)} ${esc(c.path)}</code><br>${esc(c.description)}</td><td>${esc(c.auth)}</td><td>${esc(c.request)}<br>→ ${esc(c.response)}</td><td>${esc(c.errors)}</td></tr>`).join('') + '</table>' : '<p class="muted">None.</p>');
  body += '<h2>Data model</h2>' + list((d.data_model || []).map(m => `${m.name} (${m.change}): ${m.details}`));
  body += '<h2>Test strategy</h2>' + list(d.test_strategy);
  body += '<h2>Risks</h2>' + list((d.risks || []).map(x => `${x.risk} → ${x.mitigation}`));
  body += '<h2>Assumptions</h2>' + list(d.assumptions);
  body += '<h2>Open questions</h2>' + list(d.open_questions);
  body += `<h2>Architecture diagram (Mermaid)</h2><pre>${esc(d.architecture_diagram)}</pre><h2>Sequence diagram (Mermaid)</h2><pre>${esc(d.sequence_diagram)}</pre>`;
} else if (r.subject_kind === 'backlog') {
  const b = art.backlog || {};
  const pts = (b.tasks || []).reduce((s, t) => s + (t.points || 0), 0);
  body += `<div class="card"><p>${esc(b.summary)}</p><p><b>${(b.tasks || []).length} tasks · ${pts} points</b></p></div>`;
  body += teamAnswers(r.team_answers);
  if ((art.warnings || []).length) body += '<div class="card warn"><b>Automatic fixes and checks</b>' + list(art.warnings) + '</div>';
  body += '<table><tr><th>#</th><th>Task</th><th>Repo</th><th>Pts</th><th>After</th></tr>' + (b.tasks || []).map((t, i) =>
    `<tr><td>${i + 1}</td><td><b>${esc(t.title)}</b><br>${esc(t.description)}${list((t.acceptance_criteria || []).map(x => 'Done when ' + x.replace(/^done when\s*/i, '')))}${(t.design_notes || []).length ? '<p class="muted">Design notes:</p>' + list(t.design_notes) : ''}</td><td>${esc(t.repo)}</td><td>${esc(t.points)}</td><td>${esc((t.depends_on || []).join(', '))}</td></tr>`).join('') + '</table>';
  body += '<h2>Notes</h2>' + list(b.notes);
} else {
  body += `<pre>${esc(JSON.stringify(art, null, 2))}</pre>`;
}

if ((r.history || []).length) body += '<h2>Decisions so far</h2>' + list(r.history.map(h => `${h.kind} v${h.version || '-'}: ${h.decision} by ${h.actor}${h.notes ? ' – ' + h.notes : ''}`));

if (r.status === 'open') {
  const canRevise = ['analysis', 'design', 'backlog'].includes(r.subject_kind);
  body += `<h2>Your decision</h2><form class="card" id="decide" method="post" action="${$env.N8N_PUBLIC_URL}/webhook/sw-decide">
    <input type="hidden" name="token" value="${esc(r.token)}">
    <label>Your name</label><input name="actor" required placeholder="e.g. Ali Faisal">
    <label>Your role</label><select name="actor_role"><option>developer</option><option>architect</option><option>tech lead</option><option>product owner</option></select>
    <label>Notes ${canRevise ? '(required for "Revise": the AI uses them to make the next version)' : '(optional)'}</label><textarea name="notes"></textarea>
    <div class="buttons"><button class="approve" name="decision" value="approved">Approve</button>
    ${canRevise ? '<button class="revise" name="decision" value="revise">Revise (new AI version)</button>' : ''}
    <button class="reject" name="decision" value="rejected">Reject (stop)</button></div></form>
<script>
// Quick check in the browser; the database checks again when the decision is saved.
const f = document.getElementById('decide');
const mark = () => document.querySelectorAll('.q').forEach((el, i) => el.classList.toggle('done',
  !!(f.elements['answer_' + i].value.trim() || f.elements['ai_decides_' + i].checked)));
document.addEventListener('input', mark); document.addEventListener('change', mark);
f.addEventListener('submit', (e) => {
  if (!e.submitter || e.submitter.value !== 'approved') return;
  const open = [...document.querySelectorAll('.q')].filter(el => !el.classList.contains('done'));
  if (open.length) { e.preventDefault(); open[0].scrollIntoView({ behavior: 'smooth', block: 'center' });
    alert('Please answer question ' + open.map(el => Number(el.id.slice(1)) + 1).join(', ') + ', or tick "Not important, the AI may decide".'); }
});
</script>`;
} else {
  body += `<div class="card warn">This review is <b>${esc(r.status)}</b>. No further action is possible on this link.</div>`;
}
return [{ json: { html: page(`${r.key} review`, body) } }];
"""

DECIDE_RESULT = HTML + r"""
const r = $input.first().json.r || {};
if (r.error) return [{ json: { route: 9, html: page('Not saved', `<h1>Not saved</h1><p>${esc(r.error)}</p><p><a href="javascript:history.back()">Back</a></p>`) } }];
const next = {
  'analysis:approved': [0, 'The analysis is approved. The Jira comment is being written and the system design (M3) has started.'],
  'design:approved':   [1, 'The design is approved. It is being saved to sw-specs and the task list (M4) has started.'],
  'design:revise':     [2, 'A new design version is being generated with your notes. You will get a new review link in Teams.'],
  'backlog:approved':  [3, 'The task list is approved. The Jira tasks are being created.'],
  'backlog:revise':    [4, 'A new task list is being generated with your notes. You will get a new review link in Teams.'],
  'analysis:revise':   [5, 'A new analysis version is being generated with your notes. You will get a new review link in Teams.'],
}[`${r.subject_kind}:${r.decision}`] || [9, 'Your decision was recorded. The pipeline stops here for this story.'];
const mode = r.settings.jira_write_mode === 'live' ? '' : ' (Jira write mode is dry_run: nothing is written to Jira, it is only recorded.)';
return [{ json: { route: next[0], event: { key: r.key, subject_id: r.subject_id, version: r.version, actor: r.actor, notes: r.notes || '' },
  html: page('Saved', `<h1>Saved: ${esc(r.decision)}</h1><p>${esc(r.key)} · ${esc(r.subject_kind)} v${esc(r.version)} · by ${esc(r.actor)}</p><p>${esc(next[1])}${esc(mode)}</p>`) } }];
"""


def review():
    w = Workflow("swReview0000001", "SW-Review page and decisions")
    w.webhook("Open review page (GET)", "sw-review", (0, 0), method="GET", respond="responseNode")
    w.sql("Load review", "select sdlc.get_review($1) as r", "[ String($json.query.token || '') ]", (220, 0))
    w.code("Render page", REVIEW_RENDER, (440, 0))
    w.respond_html("Show page", (660, 0))
    w.chain("Open review page (GET)", "Load review", "Render page", "Show page")

    y = 300
    w.webhook("Decision posted", "sw-decide", (0, y), respond="responseNode")
    w.sql("Record decision", "select sdlc.record_decision($1::jsonb) as r", "[JSON.stringify($json.body)]", (220, y))
    w.code("Decide next step", DECIDE_RESULT, (440, y))
    w.respond_html("Show result", (660, y))
    w.switch("Next step", "$('Decide next step').first().json.route > 5 ? 6 : $('Decide next step').first().json.route",
             7, (880, y))
    targets = ["sw-m1-publish", "sw-m3-publish", "sw-m3", "sw-m4-publish", "sw-m4", "sw-m1-revise"]
    names = ["Publish analysis (M1)", "Publish design (M3)", "Revise design (M3)", "Create tasks (M4)", "Revise tasks (M4)",
             "Revise analysis (M1)"]
    for i, (t, n) in enumerate(zip(targets, names)):
        body = "JSON.stringify({ ...$('Decide next step').first().json.event" + (
            ", revise: true" if "Revise" in n else "") + " })"
        w.http(n, "POST", f"{LOCAL}/{t}", (1120, y - 200 + i * 100), body, timeout=30000,
               on_error="continueRegularOutput")
        w.link("Next step", n, i)
    w.chain("Decision posted", "Record decision", "Decide next step", "Show result", "Next step")
    return w


FIGMA = {"httpHeaderAuth": {"id": "swFigmaToken001", "name": "Figma token"}}

# =====================================================================================  SW-M3 design
M3_TEAMS = TEAMS_CARD + r"""
const s = $('Design context').first().json.c.settings;
if (String(s.teams_notify) !== 'true') return [];
const c = $('Design context').first().json.c;
const res = $('Gateway: generate design').first().json; const d = res.design;
const saved = $('Save design').first().json.r;
const card = teamsCard(`M3 system design ready for review: ${c.key} (v${saved.version})`, c.title, [
  ['Files', `${d.changes.length} (${d.changes.filter(x => x.change === 'new').length} new)`],
  ['API endpoints', d.api_contracts.length], ['Open questions', d.open_questions.length],
  ['Figma screens', $('Figma to text').first().json.figma.screens || 'none'], ['Checks / warnings', (res.warnings || []).length], ['Revision', c.reviewer_notes ? 'yes, with reviewer notes' : 'no'],
], d.overview, `${$env.N8N_PUBLIC_URL}/webhook/sw-review?token=${saved.token}`, `${$env.JIRA_BASE_URL}/browse/${c.key}`);
return [{ json: { card } }];
"""

M3_DOCS = r"""
const r = $input.first().json.r;
const d = r.design, key = r.key, v = r.version;
const today = new Date().toISOString().slice(0, 10);
const bl = (arr) => (arr && arr.length) ? arr.map(x => `- ${x}`).join('\n') : '- None';
const head = (title) => `# ${key} – ${title}\n\n| | |\n|---|---|\n| Story | ${r.title.replace(/\|/g, '/')} |\n| Design version | v${v} |\n| Status | Pending architect approval |\n| Based on code | ${r.source || '-'} |\n| Generated | ${today} by AI (${r.model || '-'}) |\n`;
const spec = head('Specification') + `
## Overview
${d.overview}

## Scope
### In scope
${bl(d.scope_in)}

### Out of scope
${bl(d.scope_out)}

## Acceptance criteria
${bl(d.acceptance_criteria)}

## API contracts
${(d.api_contracts || []).length ? d.api_contracts.map(c => `### ${c.method} ${c.path}\n${c.description}\n\n- Auth: ${c.auth}\n- Request: ${c.request}\n- Response: ${c.response}\n- Errors: ${c.errors}`).join('\n\n') : 'No API changes.'}

## Data model
${(d.data_model || []).length ? d.data_model.map(m => `- **${m.name}** (${m.change}): ${m.details}`).join('\n') : 'No data model changes.'}

## Assumptions
${bl(d.assumptions)}

## Open questions
${bl(d.open_questions)}
`;
const plan = head('Implementation plan') + `
## Files
| Repo | File | Change | What |
|---|---|---|---|
${(d.changes || []).map(c => `| ${c.repo} | \`${c.path}\` | ${c.change} | ${String(c.description).replace(/\|/g, '/').replace(/\n/g, ' ')} |`).join('\n')}

## Steps
${(d.implementation_steps || []).map((x, i) => `${i + 1}. ${x}`).join('\n')}

## Test strategy
${bl(d.test_strategy)}

## Risks
| Risk | Mitigation |
|---|---|
${(d.risks || []).map(x => `| ${String(x.risk).replace(/\|/g, '/')} | ${String(x.mitigation).replace(/\|/g, '/')} |`).join('\n')}
${(r.warnings || []).length ? '\n## Automatic checks\n' + bl(r.warnings) + '\n' : ''}`;
const diagrams = head('Diagrams') + `
## Architecture
\`\`\`mermaid
${d.architecture_diagram}
\`\`\`

## Main request flow
\`\`\`mermaid
${d.sequence_diagram}
\`\`\`
`;
return [
  { json: { which: 'architecture', mermaid: d.architecture_diagram, docs: { 'spec.md': spec, 'plan.md': plan, 'diagrams.md': diagrams } } },
  { json: { which: 'sequence', mermaid: d.sequence_diagram } },
];
"""

M3_SPECS_REQ = r"""
const r = $('Load approved design').first().json.r;
const docsItem = $('Render spec documents').first().json;
const rendered = $input.all();
const documents = { ...docsItem.docs };
const warnings = [];
rendered.forEach((it, i) => {
  const which = i === 0 ? 'architecture' : 'sequence';
  const svg = typeof it.json.data === 'string' ? it.json.data : '';
  if (svg.trim().startsWith('<svg') || svg.includes('<svg')) documents[`${which}.svg`] = svg;
  else warnings.push(`${which} diagram could not be rendered by Kroki: ${JSON.stringify(it.json.error || it.json).slice(0, 300)}`);
});
const live = r.settings.specs_write_mode === 'live';
return [{ json: { live, warnings, design_id: r.id, request: {
  key: r.key, version: r.version, approved_by: $('Publish request').first().json.body.actor,
  design_version_id: r.id, source: r.source || '', model: r.model || '', documents } } }];
"""

M3_COMMENT = ADF_BUILD + r"""
const r = $('Load approved design').first().json.r;
const req = $('Specs writer request').first().json;
let specs = null;
if (req.live) {
  const w = $('Specs writer (Lambda)').first().json;
  if (w.error || !w.folder) throw new Error('specs_writer failed: ' + JSON.stringify(w).slice(0, 500));
  specs = w;
}
const d = r.design, key = r.key, v = r.version;
const ev = $('Publish request').first().json.body;
const today = new Date().toISOString().slice(0, 10);
const blocks = [
  H(3, `AI system design v${v}`), P(d.overview),
  P(strong('Files:')), UL(d.changes.map(c => [`[${c.repo}] `, codeT(c.path), ` (${c.change})`])),
  P(strong('Open questions:')), listOrNone(d.open_questions),
  P(` Approved by ${ev.actor} on ${today}`),
  specs ? P(['Full spec, plan and diagrams: ', `${specs.folder} in sw-specs `, link(specs.url, specs.url)])
        : P('Full spec, plan and diagrams: not saved to sw-specs yet (specs write mode is dry_run).'),
];
return [{ json: {
  specs: specs ? { design_id: r.id, folder: specs.folder, commit: specs.commit_id, url: specs.url } : { design_id: r.id },
  comment: { key, kind: 'comment', idempotency_key: `${key}:m3:design-v${v}:comment`,
             payload: { method: 'POST', path: `/rest/api/3/issue/${key}/comment`, body: { body: DOC(blocks) } } },
  next: { key },
} }];
"""


def m3():
    w = Workflow("swM3Design00001", "SW-M3 System design")
    w.webhook("Start (POST sw-m3)", "sw-m3", (0, 0))
    w.sql("Design context", "select sdlc.design_context($1::jsonb) as c", "[JSON.stringify($json.body)]", (220, 0))
    w.http("Figma: list sections", "GET",
           "=https://api.figma.com/v1/files/{{ $json.c.settings.figma_file_key || 'not-configured' }}?depth=2",
           (440, 0), creds=FIGMA, timeout=120000, on_error="continueRegularOutput", auth="httpHeaderAuth")
    w.code("Find story section", FIGMA_TEXT + r"""
const c = $('Design context').first().json.c, f = $input.first().json;
const ids = (c.settings.figma_file_key && f.document) ? storySectionIds(f, c.key) : [];
return [{ json: { ids, file_name: f.name || '', note: f.document ? '' : 'Figma file not read: ' + JSON.stringify(f.error || f).slice(0, 200) } }];
""", (660, 0))
    w.switch("Has Figma section?", "$json.ids.length ? 1 : 0", 2, (880, 0))
    w.http("Figma: read section", "GET",
           "=https://api.figma.com/v1/files/{{ $('Design context').first().json.c.settings.figma_file_key }}/nodes?ids={{ $json.ids.join(',') }}",
           (1100, 100), creds=FIGMA, timeout=180000, on_error="continueRegularOutput", auth="httpHeaderAuth")
    w.code("Figma to text", FIGMA_TEXT + r"""
const c = $('Design context').first().json.c, found = $('Find story section').first().json;
const section = found.ids.length ? pickSection($input.first().json) : null;
if (!section) return [{ json: { figma_text: '', figma: { screens: 0, note: found.note || 'No Figma section named after ' + c.key } } }];
const r = figmaText(section, c.settings.figma_file_key, found.file_name);
return [{ json: { figma_text: r.text, figma: { section: section.name, screens: r.screens, image_screens: r.image_screens, chars: r.text.length } } }];
""", (1320, 0))
    w.gateway("Gateway: generate design", "/generate-design",
              "JSON.stringify({ key: $('Design context').first().json.c.key, title: $('Design context').first().json.c.title, "
              "description: $('Design context').first().json.c.snapshot.description, "
              "acceptance_criteria: $('Design context').first().json.c.snapshot.acceptance_criteria, "
              "analysis: $('Design context').first().json.c.analysis, code_findings: $('Design context').first().json.c.code_findings, "
              "figma: $json.figma_text, previous_design: $('Design context').first().json.c.previous_design, "
              "reviewer_notes: $('Design context').first().json.c.reviewer_notes, "
              "provider: $('Design context').first().json.c.snapshot.provider || '' })", (1540, 0), retry=True)
    w.sql("Save design", "select sdlc.save_design($1::jsonb) as r",
          "[JSON.stringify({ key: $('Design context').first().json.c.key, analysis_id: $('Design context').first().json.c.analysis_id, "
          "repos: $('Design context').first().json.c.repos, response: $json, status: 'ok', figma_text: $('Figma to text').first().json.figma_text, "
          "reviewer_notes: $('Design context').first().json.c.reviewer_notes, execution: $execution.id })]", (1760, 0))
    w.code("Teams message", M3_TEAMS, (1980, 0))
    w.http("Teams: ask for review", "POST", "={{ $env.TEAMS_WEBHOOK_URL }}", (2200, 0), "JSON.stringify($json.card)",
           timeout=30000, on_error="continueRegularOutput")
    w.chain("Start (POST sw-m3)", "Design context", "Figma: list sections", "Find story section", "Has Figma section?")
    w.link("Has Figma section?", "Figma to text", 0)
    w.link("Has Figma section?", "Figma: read section", 1)
    w.chain("Figma: read section", "Figma to text")
    w.chain("Figma to text", "Gateway: generate design", "Save design", "Teams message", "Teams: ask for review")

    y = 400
    w.webhook("Publish request", "sw-m3-publish", (0, y))
    w.sql("Load approved design",
          "select jsonb_build_object('id', d.id, 'key', d.jira_key, 'version', d.version, 'design', d.design, "
          "'warnings', d.warnings, 'title', s.title, 'model', r.model, 'settings', sdlc.get_settings(), "
          "'source', (select string_agg(x->>'repo' || ' @ ' || left(x->>'commit', 7), ', ') "
          "from sdlc.analyses a, jsonb_array_elements(a.code_findings->'repos') x where a.id = d.analysis_id and x->>'status' = 'ok')) as r "
          "from sdlc.designs d join sdlc.stories s on s.jira_key = d.jira_key left join sdlc.runs r on r.id = d.run_id "
          "where d.id = $1 and d.status = 'approved'", "[ $json.body.subject_id ]", (220, y))
    w.code("Render spec documents", M3_DOCS, (440, y))
    w.add("Render diagram (Kroki)", "n8n-nodes-base.httpRequest", 4.2, {
        "method": "POST", "url": "={{ $env.KROKI_URL }}/mermaid/svg", "sendBody": True, "contentType": "raw",
        "rawContentType": "text/plain", "body": "={{ $json.mermaid }}",
        "options": {"timeout": 60000, "response": {"response": {"responseFormat": "text"}}}},
        (660, y), onError="continueRegularOutput")
    w.code("Specs writer request", M3_SPECS_REQ, (880, y))
    w.switch("Write to sw-specs?", "$json.live ? 1 : 0", 2, (1100, y))
    w.http("Specs writer (Lambda)", "POST", "={{ $env.SPECS_WRITER_URL }}", (1320, y + 100),
           "JSON.stringify($json.request)", {"httpHeaderAuth": {"id": "swGatewayKey001", "name": "Gateway API key"}},
           60000, on_error="continueRegularOutput", auth="httpHeaderAuth")
    w.code("Build Jira comment", M3_COMMENT, (1540, y))
    w.sql("Save specs result", "select sdlc.save_specs_result($1::jsonb) as r", "[JSON.stringify($json.specs)]", (1760, y))
    w.http("Post comment (via Jira writer)", "POST", JW, (1980, y),
           "JSON.stringify($('Build Jira comment').first().json.comment)", timeout=90000)
    w.http("Start M4 task list", "POST", f"{LOCAL}/sw-m4", (2200, y),
           "JSON.stringify($('Build Jira comment').first().json.next)", timeout=30000, on_error="continueRegularOutput")
    w.chain("Publish request", "Load approved design", "Render spec documents", "Render diagram (Kroki)",
            "Specs writer request", "Write to sw-specs?")
    w.link("Write to sw-specs?", "Build Jira comment", 0)
    w.link("Write to sw-specs?", "Specs writer (Lambda)", 1)
    w.chain("Specs writer (Lambda)", "Build Jira comment")
    w.chain("Build Jira comment", "Save specs result", "Post comment (via Jira writer)", "Start M4 task list")
    return w


# =====================================================================================  SW-M4 backlog
M4_TEAMS = TEAMS_CARD + r"""
const c = $('Backlog context').first().json.c;
if (String(c.settings.teams_notify) !== 'true') return [];
const res = $('Gateway: generate backlog').first().json; const b = res.backlog;
const saved = $('Save backlog').first().json.r;
const by = {}; for (const t of b.tasks) by[t.domain] = (by[t.domain] || 0) + 1;
const pts = b.tasks.reduce((s, t) => s + t.points, 0);
const card = teamsCard(`M4 task list ready for review: ${c.key} (v${saved.version})`, c.title, [
  ['Tasks', `${b.tasks.length} (${pts} points)`], ['By domain', Object.entries(by).map(([k, v]) => `${k} ${v}`).join(', ')],
  ['Automatic fixes', (res.warnings || []).length], ['Revision', c.reviewer_notes ? 'yes, with reviewer notes' : 'no'],
], b.summary, `${$env.N8N_PUBLIC_URL}/webhook/sw-review?token=${saved.token}`, `${$env.JIRA_BASE_URL}/browse/${c.key}`);
return [{ json: { card } }];
"""

M4_TASKS = ADF_BUILD + r"""
const c = $input.first().json.c;
const key = c.key, v = c.version, s = c.settings, base = $env.JIRA_BASE_URL;
const specs = c.specs_folder ? [' Spec: ', link(c.specs_folder, c.specs_url), ` (commit ${String(c.specs_commit || '').slice(0, 8)})`]
                             : [' Spec: not saved to sw-specs (dry run).'];
return c.backlog.tasks.map((t, i) => {
  const n = i + 1;
  const desc = DOC([
    P(['Part of ', card(`${base}/browse/${key}`), ` (${c.title}).`]),
    t.repo ? P(`Repo: ${t.repo}`) : null,
    P(t.description),
    P(strong('Acceptance criteria')),
    UL((t.acceptance_criteria || []).map(a => /^done when/i.test(a) ? a : `Done when ${a}`)),
    (t.files || []).length ? P(strong('Files')) : null, (t.files || []).length ? UL(t.files.map(f => [codeT(f)])) : null,
    (t.figma_links || []).length ? P(strong('Figma')) : null, (t.figma_links || []).length ? UL(t.figma_links.map(f => [link(f, f)])) : null,
    (t.design_notes || []).length ? P(strong('Design notes')) : null, (t.design_notes || []).length ? UL(t.design_notes) : null,
    (t.depends_on || []).length ? P(`Do after task(s): ${t.depends_on.join(', ')} of this list`) : null,
    RULE,
    P([`AI-generated task ${n} from task list v${v}, approved design v${c.design_version}.`, ...specs]),
  ]);
  const labels = ['ai-generated', `ai-bv${c.backlog_id}`, `ai-t${n}`, `size-${t.size}`];
  if (t.repo) labels.push(`repo-${t.repo}`);
  const fields = { project: { key: $env.JIRA_PROJECT_KEY || key.split('-')[0] }, issuetype: { name: 'Task' },
                   summary: t.title, description: desc, labels };
  if (t.points) fields[s.story_points_field] = t.points;
  return { json: { n, title: t.title, key, kind: 'task', idempotency_key: `${key}:m4:backlog-v${v}:task-${n}`,
                   payload: { method: 'POST', path: '/rest/api/3/issue', body: { fields } } } };
});
"""

M4_FOLLOWUPS = ADF_BUILD + r"""
const c = $('Publish context').first().json.c;
const tasks = $('One Jira task per item').all().map(i => i.json);
const results = $input.all().map(i => i.json);
const key = c.key, v = c.version, base = $env.JIRA_BASE_URL;
const links = [], rows = [];
results.forEach((r, i) => {
  const t = tasks[i];
  if (r.result_key) {
    links.push({ key, kind: 'link', idempotency_key: `${key}:m4:backlog-v${v}:link-${t.n}`,
      payload: { method: 'POST', path: '/rest/api/3/issueLink',
                 body: { type: { name: c.settings.jira_link_type }, inwardIssue: { key: r.result_key }, outwardIssue: { key } } } });
    rows.push([card(`${base}/browse/${r.result_key}`), ` - ${t.title}`]);
  } else {
    rows.push([`(not created: ${r.mode === 'dry_run' ? 'dry run' : r.status}) [${t.n}] ${t.title}`]);
  }
});
const comment = { key, kind: 'comment', idempotency_key: `${key}:m4:backlog-v${v}:comment`,
  payload: { method: 'POST', path: `/rest/api/3/issue/${key}/comment`, body: { body: DOC([H(3, 'AI task list created (M4)'), UL(rows)]) } } };
return [{ json: { links, comment, created: results.filter(r => r.result_key).length, total: results.length } }];
"""


def m4():
    w = Workflow("swM4Backlog0001", "SW-M4 Task list (backlog)")
    w.webhook("Start (POST sw-m4)", "sw-m4", (0, 0))
    w.sql("Backlog context", "select sdlc.backlog_context($1::jsonb) as c", "[JSON.stringify($json.body)]", (220, 0))
    w.gateway("Gateway: generate backlog", "/generate-backlog",
              "JSON.stringify({ key: $json.c.key, title: $json.c.title, repos: $json.c.repos, design: $json.c.design, "
              "story: $json.c.snapshot.description, figma: $json.c.figma_text, previous_backlog: $json.c.previous_backlog, "
              "reviewer_notes: $json.c.reviewer_notes, provider: $json.c.snapshot.provider || '' })", (440, 0), retry=True)
    w.sql("Save backlog", "select sdlc.save_backlog($1::jsonb) as r",
          "[JSON.stringify({ key: $('Backlog context').first().json.c.key, design_id: $('Backlog context').first().json.c.design_id, "
          "response: $json, status: 'ok', reviewer_notes: $('Backlog context').first().json.c.reviewer_notes, execution: $execution.id })]",
          (660, 0))
    w.code("Teams message", M4_TEAMS, (880, 0))
    w.http("Teams: ask for review", "POST", "={{ $env.TEAMS_WEBHOOK_URL }}", (1100, 0), "JSON.stringify($json.card)",
           timeout=30000, on_error="continueRegularOutput")
    w.chain("Start (POST sw-m4)", "Backlog context", "Gateway: generate backlog", "Save backlog", "Teams message",
            "Teams: ask for review")

    y = 400
    w.webhook("Publish request", "sw-m4-publish", (0, y))
    w.sql("Publish context", "select sdlc.publish_backlog_context($1::jsonb) as c", "[JSON.stringify($json.body)]", (220, y))
    w.code("One Jira task per item", M4_TASKS, (440, y))
    w.http("Create task (via Jira writer)", "POST", JW, (660, y),
           "JSON.stringify({ key: $json.key, kind: $json.kind, idempotency_key: $json.idempotency_key, payload: $json.payload })",
           timeout=90000)
    w.code("Plan links and comment", M4_FOLLOWUPS, (880, y))
    w.code("One link per task", "return $input.first().json.links.map(l => ({ json: l }));", (1100, y - 100))
    w.http("Link task to story (via Jira writer)", "POST", JW, (1320, y - 100), "JSON.stringify($json)", timeout=90000)
    w.http("Post comment (via Jira writer)", "POST", JW, (1100, y + 100),
           "JSON.stringify($('Plan links and comment').first().json.comment)", timeout=90000)
    w.sql("Mark story done", "select sdlc.mark_story($1, 'done', 'done') as r",
          "[ $('Publish context').first().json.c.key ]", (1320, y + 100))
    w.chain("Publish request", "Publish context", "One Jira task per item", "Create task (via Jira writer)",
            "Plan links and comment", "One link per task", "Link task to story (via Jira writer)")
    w.chain("Plan links and comment", "Post comment (via Jira writer)", "Mark story done")
    return w


# =====================================================================================  SW-Jira events
# Stories start by themselves when they carry the trigger label (only if setting auto_start = true):
#  * Jira signal: a Jira Automation rule POSTs {"key": "{{issue.key}}"} to /webhook/sw-jira-event with header
#    X-Webhook-Secret (n8n credential "Jira event secret").
#  * Catch-up every 30 minutes, for signals missed while the VM was off.
# Jira is always asked again (the label and type must really be there), and claim_story() makes sure a story
# that is already running, waiting or finished is never started twice (claim_stories, max auto_start_max per run).
EVENT_SEARCH = r"""
const s = (__SETTINGS__).first().json.s;
if (String(s.auto_start) !== 'true') return [];
const q = (v) => '"' + String(v).replace(/["\\]/g, '\\$&') + '"';
const types = String(s.trigger_issue_types || 'Story').split(',').map(t => q(t.trim())).join(', ');
const base = `project = ${q($env.JIRA_PROJECT_KEY || 'SW')} AND labels = ${q(s.trigger_label)} AND issuetype in (${types})`;
__BODY__
"""
EVENT_SIGNAL = EVENT_SEARCH.replace("__SETTINGS__", "$('Settings (signal)')").replace("__BODY__", r"""
const b = $('Jira signal (POST sw-jira-event)').first().json.body || {};
const key = String(b.key || (b.issue && b.issue.key) || '').trim().toUpperCase();
if (!/^[A-Z][A-Z0-9]+-\d{1,7}$/.test(key)) return [];
return [{ json: { jql: `${base} AND key = ${key}` } }];
""")
EVENT_CATCHUP = EVENT_SEARCH.replace("__SETTINGS__", "$('Settings (catch-up)')").replace("__BODY__", r"""
return [{ json: { jql: `${base} ORDER BY created ASC` } }];
""")
EVENT_KEYS = r"""
const seen = new Set(); const stories = [];
for (const it of $input.all()) for (const i of (it.json.issues || [])) {
  if (seen.has(i.key)) continue; seen.add(i.key);
  stories.push({ key: i.key, title: (i.fields || {}).summary || i.key });
}
return stories.length ? [{ json: { stories } }] : [];
"""
EVENT_SECRET = {"httpHeaderAuth": {"id": "swJiraEventKey1", "name": "Jira event secret"}}


def jira_event():
    w = Workflow("swJiraEvent0001", "SW-Jira events (auto-start labelled stories)")
    w.add("Jira signal (POST sw-jira-event)", "n8n-nodes-base.webhook", 2,
          {"httpMethod": "POST", "path": "sw-jira-event", "responseMode": "onReceived",
           "authentication": "headerAuth", "options": {}},
          (0, 0), creds=EVENT_SECRET, webhookId=_id("swJiraEvent0001", "hook/sw-jira-event"))
    w.sql("Settings (signal)", "select sdlc.get_settings() as s", "[]", (220, 0))
    w.code("Search for this story", EVENT_SIGNAL, (440, 0))
    w.add("Every 30 minutes", "n8n-nodes-base.scheduleTrigger", 1.2,
          {"rule": {"interval": [{"field": "minutes", "minutesInterval": 30}]}}, (0, 250))
    w.sql("Settings (catch-up)", "select sdlc.get_settings() as s", "[]", (220, 250))
    w.code("Search for labelled stories", EVENT_CATCHUP, (440, 250))
    w.http("Jira: search", "GET",
           "={{ $env.JIRA_BASE_URL }}/rest/api/3/search/jql?jql={{ encodeURIComponent($json.jql) }}"
           "&fields=summary&maxResults=100", (680, 120),
           creds=JIRA, timeout=60000, auth="httpBasicAuth")
    w.code("Stories found", EVENT_KEYS, (900, 120))
    w.sql("Claim stories", "select sdlc.claim_stories($1::jsonb) as r", "[JSON.stringify($json)]", (1120, 120))
    w.code("Only newly claimed", "return ($input.first().json.r.claimed || []).map(key => ({ json: { key } }));",
           (1340, 120))
    w.http("Start M1", "POST", f"{LOCAL}/sw-m1", (1560, 120), "JSON.stringify({ key: $json.key })", timeout=30000,
           on_error="continueRegularOutput")
    w.chain("Jira signal (POST sw-jira-event)", "Settings (signal)", "Search for this story", "Jira: search")
    w.chain("Every 30 minutes", "Settings (catch-up)", "Search for labelled stories", "Jira: search")
    w.chain("Jira: search", "Stories found", "Claim stories", "Only newly claimed", "Start M1")
    return w


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for wf in (errors(), jira_write(), m1(), review(), m3(), m4(), jira_event()):
        print(wf.save(OUT))
