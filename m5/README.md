# M5 Track A: OpenCode + DeepSeek (local test)

Tests whether an open-source coding agent (**OpenCode**) driven by our **DeepSeek** model (the Cloudflare Worker we already
use for M1–M4) can do M4-style tasks on its own. Everything runs in Docker on your laptop, against a small practice repo.
No product repo is touched, and nothing is pushed anywhere.

```
opencode container ──(internal network only)──> adapter container ──> Cloudflare Worker ──> DeepSeek
  works on a copy of practice-repo               makes the Worker look like the standard OpenAI API
```

## Pieces
| Path | What |
|---|---|
| `deepseek-adapter/adapter.py` | Small Python server. Turns OpenAI-style requests into Worker calls: swaps the auth header, unwraps the answer, replays it as a stream (the Worker can't stream), retries errors, logs tokens per call to `eval/logs/adapter-calls.jsonl`. The Worker and gateway are unchanged. |
| `opencode/` | The agent image (OpenCode 2.6.7, pinned) and `opencode.json`: only our model is allowed; denied: `git push`, `git remote`, `curl`, `wget`, `npm install`, web fetch/search, browser, files outside the repo, and questions to a human. |
| `docker-compose.yml` | The adapter and agent. The agent sits on an **internal network**: it can reach the adapter and nothing else on the internet. |
| `practice-repo/` | A tiny Node task tracker with tests and a CLAUDE.md (no dependencies). |
| `eval/tasks.json` | 4 tasks written like M4 tasks: due date + filter, a bug fix, priority + sort, pagination. |
| `eval/checks/` | Hidden tests, one per task. The agent never sees them. Each one fails on the untouched repo and passes on a correct solution (checked). |
| `eval/run_eval.py` | Runs each task on a fresh copy, then scores it. |
| `dc.py` | `docker compose` for this folder, with the Worker URL/key loaded from the main `.env` (never printed). |

## Run it
Needs Docker running and `CLOUDFLARE_WORKER_URL` / `CLOUDFLARE_WORKER_KEY` in the main `.env`.
```
python m5/eval/run_eval.py            # all tasks (first run builds the image, ~15 min)
python m5/eval/run_eval.py T2 T3      # only some tasks
python m5/dc.py down                  # stop the adapter afterwards
```
Results go to `m5/eval/results/<stamp>/`: `SCORES.md`, plus for each task `changes.diff` (what the agent changed),
`tests.txt` and `agent-output.txt`. A task **passes** when its hidden check and the repo's own tests all pass.

## Try one task by hand
```
python m5/dc.py up -d adapter
python m5/dc.py --profile agent run --rm -v "<full path to a repo copy>:/work" opencode \
  opencode run --standalone --auto --model starwall/deepseek-v4.1-flash "your task here"
```

## Known limits
- The Worker returns at most ~8,000 output tokens per answer, so very large single-file rewrites can be cut short.
- No real streaming. The adapter waits for the full answer, then replays it.
- On startup OpenCode tries to download its model list from the internet. That is blocked on purpose and is harmless.
