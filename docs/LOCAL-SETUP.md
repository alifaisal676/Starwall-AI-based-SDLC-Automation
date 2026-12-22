# Run the AI SDLC pipeline (M1–M4) on your own PC

About 20 minutes. Everything runs locally in Docker. In the default **dry_run** mode, nothing is written to Jira
or to the `sw-specs` repo, so it is safe to experiment.

## Checklist
- [ ] Access to this GitHub repo (Ali adds you as a collaborator)
- [ ] From Ali, sent privately: `GATEWAY_API_KEY` and `CODE_FINDER_URL`
- [ ] Your own Jira API token and Figma token
- [ ] Docker Desktop, Git and Python installed
- [ ] Steps 2–7 below

## 1. Install
- **Docker Desktop** (with WSL2 on Windows), and start it.
- **Git** and **Python 3.10+** (no extra Python packages needed).

## 2. Get the code
```
git clone https://github.com/alifaisal676/Starwall-AI-based-SDLC-Automation.git
cd Starwall-AI-based-SDLC-Automation
```

## 3. Create `.env`
Copy `.env.example` to `.env` and fill it in. **Never commit `.env`** (it is gitignored).

| Setting | Where to get it |
|---|---|
| `POSTGRES_USER` | keep `sdlc_admin` (the test tools expect it) |
| `POSTGRES_PASSWORD`, `N8N_ENCRYPTION_KEY` | make up two long random strings, keep them |
| `TZ` | `Asia/Karachi` |
| `GATEWAY_API_KEY`, `CODE_FINDER_URL` | from Ali, sent privately |
| `SPECS_WRITER_URL`, `DOCS_COLLECTOR_URL` | leave empty (not used in dry_run) |
| `CLOUDFLARE_WORKER_URL`, `CLOUDFLARE_WORKER_KEY` | leave as they are (only for the local test gateway) |
| `JIRA_BASE_URL` | `https://mystarwall.atlassian.net` |
| `JIRA_EMAIL`, `JIRA_API_TOKEN` | **your own** Jira account: https://id.atlassian.com/manage-profile/security/api-tokens |
| `FIGMA_TOKEN` | your own Figma token (Settings → Security → Personal access tokens, read-only) |
| `TEAMS_WEBHOOK_URL` | leave empty (see step 6) |
| `JIRA_EVENT_SECRET` | make up a long random string (only used if Jira signals are set up) |
| `N8N_PUBLIC_URL`, `PUBLIC_HOST`, `COMPOSE_FILE` | leave empty / commented (only for the GCP VM) |

## 4. Start n8n + Postgres
```
docker compose up -d
```
Open http://localhost:5678 and create your n8n owner account (any email/password; it stays on your PC).
The database schema is created automatically on the first start.

## 5. Credentials and workflows
```
python scripts/setup-credentials.py
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/deploy-workflows.ps1
```
The first creates the 5 n8n credentials from `.env`; the second imports and activates the workflows and restarts n8n.

## 6. Settings (one time)
```
docker compose exec -T postgres psql -U sdlc_admin -d sdlc -c "update sdlc.settings set value='y6PAJQbdx0pwDtiI1RGvGU' where key='figma_file_key'; update sdlc.settings set value='false' where key='teams_notify';"
```
- `figma_file_key`: the MyStarWall Figma file, so the design step can read the story's screens.
- `teams_notify=false`: your test runs don't message Ali's Teams chat; approve on the review page instead.
- Leave `jira_write_mode` and `specs_write_mode` on `dry_run`.

## 7. Run a story
```
python tools/test_run.py SW-4229
```
Runs M1 → M3 → M4 and approves each step automatically (dry_run only). Takes about 5–10 minutes.
To run on the code as it was on 11 Dec, pin the commits (full 40-character ids, see `CLAUDE.md`):
```
python tools/test_run.py SW-4229 --pin SW-backend-core=0d156c785c4ad7751f14110624869642f3ee353f
```
Then compare the AI's tasks with the team's tasks:
```
python tools/compare_tasks.py SW-4229
```
The report is written to `reports/SW-4229-AI-vs-Team-data.md`.

To review by hand instead: in n8n, open an execution of "M1", or open the review link
`http://localhost:5678/webhook/sw-review?token=...` (the token is in the `sdlc.approval_requests` table).

## If something goes wrong
- **Port already in use** (5432 or 5678): you probably run Postgres or n8n already. Stop it, or change the left
  side of the port in `docker-compose.yml` (e.g. `127.0.0.1:5433:5432`).
- **`python` not found** on Windows: use `py` instead.
- **Mac/Linux**: install PowerShell (`pwsh`) for step 5, or run the same `docker compose exec n8n n8n import:workflow`
  commands that `scripts/deploy-workflows.ps1` runs.
- **Credentials import fails**: create the n8n owner account at http://localhost:5678 first, then run it again.
- **A run fails**: open http://localhost:5678 → Executions to see which step failed, and send Ali a screenshot.

## Good to know
- Stop: `docker compose down` (your data stays). Reset everything: `docker compose down -v`.
- Don't run `deploy-workflows.ps1` while a story is running: it restarts n8n.
- Each story costs AI tokens (about 0.7 million). Please run one story at a time.
- More background: `CLAUDE.md` in the repo root.
