# Starwall AI SDLC Automation — Project Context

Owner: Ali Faisal (AI Automation Engineer, Starwall). AWS resources are tagged `owner: ali.faisal`.

## Situation (read first)
The original laptop was stolen in December 2026. The local n8n instance, its 4 workflows (M1–M4), the local
Postgres data, credentials, and all prior Claude Code sessions were lost. **What survived:** the gateway source
(`gateway/main.py`), exported Lambda code (`lambda ftns/*.zip`), and the planning documents (`Documents/`).
Everything deployed in AWS/GCP is assumed to still be running.

**Current goal:** rebuild M1–M4 as n8n workflows on a local n8n so that we are back to where we were: running
December-sprint user stories end to end and comparing AI-generated tasks with the developers' own tasks.
After that comes the improvement phase, driven by developer feedback.
Validate the rebuild against the comparison reports the old tool produced (Ali will share them).

## Big picture
The company wants the full SDLC automated (target: `Documents/Starwall_AI_SDLC_Architecture_v1.1_n8n.pdf`,
7 stages, 5 human gates, 21 workflows). We deliver incrementally (`Documents/Initial Unverified Instructions by Ahmad .txt`):

| Milestone | What | Status before loss |
|---|---|---|
| Phase 1 | PR review bot (Lambda + gateway), weekly report | **Live in AWS** (not part of the rebuild) |
| M0 | n8n + PostgreSQL in Docker, local | **Rebuilt 2026-12-18** (persistence + backup/restore tested) |
| M1 | Jira requirement analysis | **Rebuilt 2026-12-18** (dry_run) |
| M2 | Code-aware analysis (repo choice + code finder) | Lambda live; n8n part **rebuilt 2026-12-18** |
| M3 | System design / HLD → approval → `sw-specs` repo | Lambda live; n8n part **rebuilt 2026-12-18** |
| M4 | Approved design → Jira tasks per domain | n8n part **rebuilt 2026-12-18**; dev comparison resumes |
| M5–M7 | AI coding, release, ops | Not started |

The real implementation is **simpler than the v1.1 architecture**: no Control API and no outbox yet. n8n calls the
gateway and Lambdas directly, and approvals are human steps recorded in Postgres. Use the architecture doc as
the direction of travel. Do not treat it as the spec of what was built.

## Architecture as built
```
Jira (story with trigger label) ──> n8n (local, Docker) ──X-Api-Key──> AI Gateway (Cloud Run, GCP)
                                     │                                   └─> Vertex AI Gemini / Claude, or DeepSeek via Cloudflare Worker
                                     ├──X-Api-Key──> Lambda: alifaisal_code_finder  (reads CodeCommit, loops via gateway /chat)
                                     ├──X-Api-Key──> Lambda: alifaisal_specs_writer (writes approved design to sw-specs)
                                     ├──> Postgres (approvals, design versions, run records)
                                     └──> Jira (comments, sub-tasks)  ·  Figma (screens → text)
```

### AI Gateway: `gateway/main.py` (FastAPI)
- Deployed on Cloud Run: `https://sw-cs-test-430074043159.us-east5.run.app`, GCP project `starwall-450914`,
  service account `sw-ai-gateway`. Source lives in CodeCommit repo **`Ali-Test-Repo`** (us-east-2), branch
  **`Ali_AI_test`**, along with `Dockerfile`, `buildspc-gcp.yaml` and `requirements.txt`. Pushing there runs CodePipeline, which deploys it to GCP.
- Auth: header `X-Api-Key` = `GATEWAY_API_KEY`. The same key is in AWS Secrets Manager as
  `ali.faisal-gateway-api-key`. Every call is refused if the key is unset.
- **Model switch:** `SDLC_MODEL_CHOICE` (line ~90) is the one setting for M1–M4 and the code finder: `"cloudflare"` (DeepSeek,
  current) or `"gemini"`. The env var `SDLC_PROVIDER` overrides it. The PR reviewer uses `AI_PROVIDER` (gemini|claude).
  Each request may also pass `provider` for side-by-side tests.
- Endpoints (all POST except `/health`; all return JSON with `provider`, `model` and token counts):

| Endpoint | Milestone | Input (key fields) | Output |
|---|---|---|---|
| `/choose-repos` | M2 | key, title, description, labels[], components[] | `repos[{repo,reason,confidence}]`, `source` jira\|ai, `needs_confirmation` |
| `/chat` task=`find_code` | M2 | used by the code finder Lambda only | tool calls |
| `/analyze-requirement` | M1 | key, title, description, acceptance_criteria, code_findings (dict or JSON string) | `analysis{summary, ambiguities, proposed_acceptance_criteria, risks, questions, readiness}` |
| `/generate-design` | M3 | key, title, description, acceptance_criteria, **analysis** (approved M1), code_findings, figma, previous_design + reviewer_notes (revision) | `design{overview, scope_in/out, acceptance_criteria, changes[{path,change,description,repo}], implementation_steps, api_contracts, data_model, test_strategy, risks, assumptions, open_questions, architecture_diagram, sequence_diagram}`, `warnings` |
| `/generate-backlog` | M4 | key, title, repos[], **design** (approved M3), story (full text incl. test cases), figma, previous_backlog + reviewer_notes | `backlog{summary, tasks[{domain,title,description,acceptance_criteria,files,repo,size,points,depends_on,section,figma_links,design_notes}], notes}`, `warnings` |

- Jira repo override: label `repo-<name>`, or a component with the repo's name, picks the repo directly with no AI call.
- Figma input format (n8n builds this text): blocks that start with `## Screen: <name>\nFigma link: <url>`.
- M4 task domains and Jira title prefixes: `BE: `, `FE: BackOffice => ` (sw-admin), `Web: ` (starwall-frontend),
  `CST: ` (sw-cst), `Marketplace: ` (sw-store-frontend), `[UI] `, `Mobile: ` (starwall-mobile), `QA: `.
  Max 35 tasks; story points are 0/1/2/3/5; exactly one QA task comes last. Post-processing merges tests-only tasks and
  FE tasks of the same section, and drops "verify/confirm" tasks.

### Lambdas: `lambda ftns/` (AWS account 646113158085, role `lambda-exec-role-aitest`)
| Function | Purpose | Trigger |
|---|---|---|
| `alifaisal_code_finder` | M2: pins a branch to a commit; the AI searches and reads files (max 10 rounds, 15 files); returns `{repo, branch, commit, summary, relevant_files[], unknowns[], files_read[]}`. Files it never opened are demoted to unknowns. Repo notes: CLAUDE.md + `.ai-review/context.md` (both, ≤40k chars) and optional env `WORK_BRANCHES` JSON. Editable source: `lambda-src/alifaisal_code_finder/` (change of 2026-12-21, see its DEPLOY.md). | Function URL, called by n8n |
| `alifaisal_specs_writer` | M3: writes `designs/<KEY>/v<N>/{spec.md, plan.md, diagrams.md, approval.json}` to **`sw-specs`** (us-east-2, `main`) as one commit. Never overwrites. Requires `approved_by`. Replaces `\| Status \| Pending architect approval \|` in the docs. | Function URL, called by n8n |
| `alifaisal_repo_docs_collector` | One-off: collects CLAUDE.md/README/AGENTS.md/.claude/ and `.ai-review/context.md` from all repos | Function URL |
| `alifaisal_pr_reviewer` (+`_test`, DRY_RUN) | Phase 1 PR review bot: comments with severities, reads `.ai-review/context.md` from the target branch | CodeCommit PR events |
| `alifaisal_pr_review_report` | Weekly PR review report → SNS `ai-review-report` | Schedule |

All Function URLs use `AuthType: NONE` and check `X-Api-Key` in code. The URLs themselves are **not** in the
exports: get them from the AWS console.

### Repositories (CodeCommit). Keep in sync in 3 places: gateway `REPO_CATALOG`, code finder `REPOS`, docs collector `REPOS`
| Repo | Region | Default branch | Stack |
|---|---|---|---|
| SW-backend-core | us-east-2 | staging | NestJS, MySQL: core API |
| sw-feeds | us-east-2 | staging | NestJS, MongoDB: social feed |
| SW-Performance-API | us-east-2 | master | NestJS, MongoDB: OKRs/reviews |
| sw-store | us-east-2 | staging | Express.js, MongoDB: marketplace |
| sw-admin | us-east-2 | production | Angular: Back Office (company HR/admins) |
| sw-cst | us-east-2 | production | Angular: Starwall's internal CST panel |
| sw-store-frontend | us-east-2 | production | Angular: marketplace |
| starwall-frontend | us-east-1 | frontend | Angular: employee web app |
| starwall-mobile | us-east-1 | production | React Native |
| Ali-Test-Repo | us-east-2 | main / Ali_AI_test | test repo + gateway source |
| sw-specs | us-east-2 | main | approved designs (written only by specs_writer) |

## M1–M4 pipeline to rebuild in n8n (confirmed by Ali, 2026-12-18)
**Jira:** project key `SW` (issues `SW-####`). n8n uses Ali's own Jira account (email + API token); a bot account comes later.

**Trigger:**
- Testing: a manual trigger with an issue key.
- Labels (confirmed in Jira): trigger `ai-analyze`, then after processing `ai-analyzed`. Stories that already have `ai-analyzed`: SW-3480 (Nov,
  the reference story; the team made 32 tasks), SW-4000/4001/4002/4040/4143/4160/4196, plus SW-3838/3911/3946 (our own M1/M2/PR-bot stories).
- Production target: product/HR label the sprint's stories (e.g. `December`), and every story with that label is processed.
  The sprint label is **also on Tasks and Bugs**, so filter on issue type = Story (setting `trigger_issue_types`).
- December stories (2026-12-18): SW-4226 PM-01, SW-4227 SV-01, SW-4228 SV-02, SW-4229 SV-03, SW-4230 SV-04, SW-4231 PT-01,
  SW-4263 SkillDojo packages. Developers already linked their own tasks to them with "relates to" (e.g. SW-4231 has 42 links).
  **Those linked tasks are the human baseline for the comparison.**
- No `figma.com` link was found in these story descriptions. Find out where the Figma links really are (remote links? attachments?).
- **Trigger labels must be configurable** (a setting, not hard-coded).

**Steps:**
1. **Fetch** the Jira issue: summary, description, acceptance criteria (location TBD, discuss later), labels,
   components, and Figma links (they are in the story text and point to the Starwall Figma project).
2. **M2 repo choice:** `/choose-repos`. If `needs_confirmation`, a human confirms.
3. **M2 code finder:** call the Lambda once per chosen repo, then combine the results (`repos[]` list for multi-repo).
4. **M1 analysis:** `/analyze-requirement` with code_findings → **posted as a Jira comment** on the story.
5. **Approval** → **M3:** `/generate-design` (+ Figma screens as text via the Figma REST API). Store each version.
   Revisions pass `previous_design` and `reviewer_notes`.
6. **Architect approval** → render spec.md/plan.md/diagrams.md. Mermaid diagrams are rendered to SVG with an online renderer
   (probably **Kroki**: Ali remembered it as "Croaky") → `architecture.svg`/`sequence.svg` → `specs_writer` Lambda →
   **Jira comment** with the design overview plus a link to the folder in `sw-specs`.
7. **M4:** `/generate-backlog` (design + story text + Figma) → lead approval → create real Jira **tasks** (not
   sub-tasks) linked to the story with **"relates to"**, carrying domain prefixes, points and dependencies. Idempotent on retry.

**Approvals (every gate):** an n8n **Form** page. n8n sends a message through a **Microsoft Teams webhook** to the chat
between Ali and Ahmad Hassan, with a short summary, the form link and the Jira link. The form is localhost-only, so Ali approves
everything during testing. In production a developer, architect or tech lead approves. Record every decision in Postgres
(who, when, which version).

**Test mode vs live (important):** while comparing results with the developers, the workflows must **not** comment on Jira
or create tickets. They produce output for the comparison reports only. Live writes happen only after the team approves.
Build this as one switch (e.g. `JIRA_WRITE_MODE=dry_run|live`), defaulting to `dry_run`.

**Postgres:** the old tables are lost (only `m3.design_versions` with a `repo` column and `m3.approvals` are known).
Design a fresh schema for the requirements above, borrowing from `Documents/Starwall_AI_SDLC_v1.1_Postgres_Schema.sql`
(reference only, unreviewed). Keep n8n's own DB separate.

## Local stack (M0, rebuilt and verified 2026-12-18)
- `docker-compose.yml`: `postgres:17.12-alpine` + `n8n:3.6.8` (the stable tag). Ports are bound to 127.0.0.1 only. Named volumes are
  `pg_data` and `n8n_data`. Editor: http://localhost:5678.
- Databases: `n8n` (n8n's own) and `sdlc` (ours). The schema lives in `db/schema/*.sql`; `db/init/` applies it **only when the
  volume is first created**. For later schema changes, add a new numbered file and apply it by hand with psql.
- `sdlc` schema: `settings` (trigger_label, done_label, **jira_write_mode** = `dry_run`|`live`), `stories`, `runs`, `repo_choices`,
  `code_findings`, `analyses`/`designs`/`backlogs` (versioned, with status pending/approved/rejected/superseded),
  `approval_requests` (form token), `approvals` (append-only, enforced by a trigger), `jira_writes` (idempotency key + dry_run record).
- n8n credential `Postgres sdlc (local)` (id `swPgSdlc0000001`) points to the `sdlc` DB.
- Workflows read non-secret config from `$env` (GATEWAY_URL, CODE_FINDER_URL, ...). **Secrets go in n8n credentials**, never `$env`.
- Commands:
  - `.\scripts\backup.ps1` dumps both DBs to `backups\<stamp>\` and exports all workflows to `n8n\workflows\` (commit those).
  - `.\scripts\restore.ps1 -Backup <stamp> -Database sdlc|n8n [-Target name]`.
  - CLI inside the container: `docker compose exec n8n n8n <cmd>`. From Git Bash, set `MSYS_NO_PATHCONV=1`.
  - `n8n execute` while n8n is running needs `-e N8N_RUNNERS_BROKER_PORT=5690`, because port 5679 is taken.
  - Don't `source .env` in a shell: the Teams webhook URL contains `&`. Read it with Python, or let compose load it. Keep no
    space after `=`.
- Teams webhook = a Power Automate "Workflows" URL. Send `{"type":"message","attachments":[{"contentType":
  "application/vnd.microsoft.card.adaptive","content":<AdaptiveCard 1.4>}]}`. It answers HTTP 202 (verified 2026-12-18).
- Key check 2026-12-18: gateway, all 3 Lambda URLs, Jira (Ali's account, project SW) and Figma all work.
  The Figma token belongs to Zulkifal Zubairi.

## Workflows as rebuilt (2026-12-18, verified end to end on SW-3480 in dry_run)
Generated by `python tools/build_workflows.py` (helpers: `tools/wf.py`, JS in `tools/js_lib.py`) into `n8n/workflows/`;
deploy with `.\scripts\deploy-workflows.ps1` (imports, publishes, **restarts n8n**, so don't deploy during a run).
Each step calls one `sdlc.*` function (jsonb in, jsonb out; `db/schema/002`, `003`). Webhooks (localhost only):

| Workflow | Webhooks | Does |
|---|---|---|
| swM1Analysis001 | `sw-m1` {key}, `sw-m1-publish`, `sw-m1-revise` | Jira fetch → choose-repos → code finder per repo → analyze → review gate; publish = M1 comment + labels, then starts M3; revise = new analysis version from the same findings + reviewer notes |
| swM3Design00001 | `sw-m3` {key, revise?, notes?}, `sw-m3-publish` | generate-design → gate; publish = spec/plan/diagrams.md + Kroki SVGs → specs_writer (only if `specs_write_mode=live`) → comment → starts M4 |
| swM4Backlog0001 | `sw-m4`, `sw-m4-publish` | generate-backlog → gate; publish = one Task per item, Relates links (only for created tasks), story comment, story done |
| swReview0000001 | GET `sw-review?token=`, POST `sw-decide` (form: token, decision=approved\|rejected\|revise, actor, notes) | review page + decision → next step |
| swJiraWrite0001 | `sw-jira-write` | the only path to Jira; idempotent, dry_run aware |
| swErrors0000001 | error trigger | Teams alert |
| swJiraEvent0001 | `sw-jira-event` (header X-Webhook-Secret, credential `Jira event secret`) + every 30 min | auto-start: Jira Automation signal or catch-up search for `trigger_label` Stories → `sdlc.claim_stories` (never twice, max `auto_start_max`) → `sw-m1`. Only when setting `auto_start=true` (false on laptops) |

Deployment (2026-12-22): `docs/VM-DEPLOYMENT.md` (GCP VM, Caddy doorman `docker-compose.vm.yml` + `deploy/Caddyfile` opens only
sw-review, sw-decide, sw-jira-event; editor via IAP SSH tunnel; `N8N_PUBLIC_URL` for review links; `deploy/backup.sh`).
M1 gate (2026-12-28, `db/schema/005_answers.sql`): approving an analysis needs an answer to every question, or the tick "the AI may decide" (checked in `sdlc.record_decision`). Answers are stored on `analyses.answers` + the approval row and reach M3 as `decisions_from_team` (binding) / `questions_left_to_ai` inside the analysis (no gateway change). `test_run.py --answers file.json` (keyword → answer).
Gate test (dry_run): `python tools/gate_test.py <unprocessed story>` (signal, revise/approve at M1/M3/M4, retry, reject).

Figma: the screens are NOT linked in Jira. They live in the MyStarWall file (`y6PAJQbdx0pwDtiI1RGvGU`, setting `figma_file_key`),
page "December Sprint", one section per story named `<code> · <KEY> · <name>`. M3 picks the copy with a "Story notes" frame,
turns screens into `## Screen:` text (max 19k chars; gateway cuts at 20k). Pasted-image screens can't be read. n8n credential
`Figma token` (swFigmaToken001). The token cannot read file version history (403), so old Figma states can't be pinned.
Re-running an old story on old code: `python tools/test_run.py SW-4231 --pin SW-backend-core=<full 40-char sha> ...`
(test driver; approves gates as "Claude (test run for Ali Faisal)"; dry_run only; `--start m3|m4` retries a step).
Old commits are in CloudWatch `/aws/lambda/alifaisal_code_finder` (8-char ids; get full ids from the CodeCommit console).
11 Dec commits: SW-backend-core 0d156c785c4ad7751f14110624869642f3ee353f (4229/4230/4231), ae73f748dad1467140c69942f1555425d8bb223a
(4226/4227/4228); sw-feeds 3e37e4b17a51749306f81ec869666be4969468d4; sw-admin d32bb8d0bfacb65c3b9b096d83196fa7266b60e6;
SW-Performance-API f532a8ade0ac6d047ff38d94f707816c7dc736aa; starwall-frontend da76262b41f8beaf4c817fd0b640be0153cd2dfb.
/generate-backlog returns 502 "invalid backlog JSON" in ~2 of 6 calls (DeepSeek); M4 retries once.
Comparison data: `python tools/compare_tasks.py SW-xxxx` → `reports/<KEY>-AI-vs-Team-data.md` (team = Relates links without `ai-*` labels).
SW-3480 run: ~500k input tokens for the code finder (3 repos), 15 AI tasks / 31 pts vs team 32 tasks / 62 pts.

## Hard rules
- **Never commit secrets** (gateway key, Jira/Figma tokens, n8n encryption key, DB passwords). Use `.env` (gitignored)
  and n8n credentials. Keep a `.env.example` with placeholder values only.
- AI output is untrusted: validate its JSON before anything is written to Jira or a repo. Nothing reaches Jira
  or `sw-specs` without a recorded human approval. A Jira comment does not count as an approval.
- Read-only toward product repos. Only `specs_writer` writes, and only to `sw-specs`.
- Do not modify the live gateway or Lambdas without being asked. A gateway change means a push to `Ali-Test-Repo`, which
  redeploys the shared Cloud Run service that the live PR reviewer also uses.
- Cost control: keep token limits; don't loop on model calls; test one story at a time.
- n8n stays local (`http://localhost:5678`). Do not expose the editor or webhooks publicly.
- Export every workflow's JSON into this repo after changes. That is our backup and the lesson from the stolen laptop.

## Environment (new laptop, Windows 11, PowerShell)
Installed (2026-12-18): Git 2.56, Python 3.15 (user PATH), Docker Desktop 29.10 + Compose v5.8 on WSL2. No Node
(not needed: n8n runs in Docker). This folder is a git repo (`main`), pushed to GitHub `alifaisal676/Starwall-AI-based-SDLC-Automation`.
Setup for other developers: `docs/LOCAL-SETUP.md` (+ `scripts/setup-credentials.py`).

## Access
- AWS console and GCP console: Ali has access. AWS CLI is not configured; permissions must be requested from Hamza. Not needed
  for M1–M4, because n8n reaches the Lambdas through Function URLs.
- Secrets (gateway key, Lambda URLs, Jira token, Figma token, Teams webhook) go into `.env` (gitignored), never into chat or git.

## Open questions (update this file when answered)
- Where the acceptance criteria live in Jira (description or a custom field). Discuss later.
- Where the docs-collector output and `repo-catalog.md` went (both were local, so likely lost; we can re-run the collector).
- Comparison report format and the stories it covered (Ali will share).
