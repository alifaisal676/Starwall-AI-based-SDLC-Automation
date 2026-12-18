"""Drive one story through M1 -> M3 -> M4 for testing, approving every gate as a test actor.

Usage:  python tools/test_run.py SW-4231 [--timeout-min 45] [--pin SW-backend-core=<sha> ...] [--start m3|m4]

--pin makes the code finder read that commit instead of the branch head (to re-run a story on old code).

Only for dry_run testing: refuses to run when jira_write_mode is live. Approvals are recorded as
"Claude (test run for Ali Faisal)" so they can be told apart from real human decisions.
"""
import json
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = "http://localhost:5678/webhook"
ACTOR = "Claude (test run for Ali Faisal)"


def psql(sql, db="sdlc"):
    out = subprocess.run(["docker", "compose", "exec", "-T", "postgres", "psql", "-U", "sdlc_admin", "-d", db, "-At",
                          "-F", "\t", "-c", sql], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True)
    return [line.split("\t") for line in out.stdout.strip().splitlines() if line]


def post(path, data, form=False):
    body = urllib.parse.urlencode(data).encode() if form else json.dumps(data).encode()
    ctype = "application/x-www-form-urlencoded" if form else "application/json"
    req = urllib.request.Request(f"{HOOK}/{path}", data=body, headers={"Content-Type": ctype}, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def main():
    key = sys.argv[1].upper()
    limit = 60 * float(sys.argv[sys.argv.index("--timeout-min") + 1]) if "--timeout-min" in sys.argv else 45 * 60
    mode = psql("select value from sdlc.settings where key = 'jira_write_mode'")[0][0]
    if mode != "dry_run":
        sys.exit(f"jira_write_mode is {mode}; this driver only runs in dry_run")
    last_exec = int(psql("select coalesce(max(id), 0) from execution_entity", "n8n")[0][0])
    t0 = time.time()
    pin = dict(a.split("=", 1) for i, a in enumerate(sys.argv) if i and sys.argv[i - 1] == "--pin")
    start = sys.argv[sys.argv.index("--start") + 1] if "--start" in sys.argv else "m1"  # m1 | m3 | m4 (retry a later step)
    print(f"{key}: starting {start.upper()}" + (f" pinned to {pin}" if pin else ""), flush=True)
    post(f"sw-{start}", {"key": key, "pin": pin} if start == "m1" else {"key": key})
    approved = set()
    while time.time() - t0 < limit:
        time.sleep(15)
        bad = psql(f"select id, \"workflowId\", status from execution_entity where id > {last_exec} "
                   f"and status in ('error', 'crashed') and \"workflowId\" <> 'swErrors0000001'", "n8n")
        if bad:
            sys.exit(f"{key}: failed executions {bad} (inspect with scratchpad lastexec.py)")
        stage = psql(f"select stage, status from sdlc.stories where jira_key = '{key}'")
        if stage and stage[0] == ["done", "done"]:
            print(f"{key}: done in {int(time.time() - t0)}s", flush=True)
            return
        for token, kind, sid in psql(
                f"select q.token, q.subject_kind, q.subject_id from sdlc.approval_requests q "
                f"where q.jira_key = '{key}' and q.status = 'open'"):
            if token in approved:
                continue
            html = post("sw-decide", {"token": token, "decision": "approved", "actor": ACTOR, "actor_role": "tester",
                                      "notes": "Automated end-to-end test approval (dry run)"}, form=True)
            ok = "Saved: approved" in html
            print(f"{key}: {kind} #{sid} {'approved' if ok else 'NOT approved'} at {int(time.time() - t0)}s", flush=True)
            if not ok:
                sys.exit(f"{key}: approval refused")
            approved.add(token)
    sys.exit(f"{key}: timed out after {int(limit)}s")


if __name__ == "__main__":
    main()
