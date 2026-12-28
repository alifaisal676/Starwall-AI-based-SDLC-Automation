"""Live-flow test of the approval gates, in dry_run (deployment readiness, step B4).

Usage:  python tools/gate_test.py SW-4230 [--timeout-min 60]

Pick a story that has never been processed (not in sdlc.stories). The test:
  1. Jira signal: refused without / with a wrong secret; ignored while auto_start is off; with auto_start on,
     the story starts by itself, and a second signal does NOT start it twice.
  2. M1 analysis: Revise with notes -> a new version v2 -> Approve.
  3. M3 design:   Revise with notes -> v2 (built from v1 + notes) -> Approve.
  4. M4 tasks:    Revise with notes -> v2 -> Approve -> tasks recorded (dry_run, nothing sent to Jira).
  5. Retry: publishing the same task list again creates no duplicates.
  6. An old link can't be used twice. Reject: a new task list is rejected -> story stops, nothing published.
Settings changed for the test (auto_start, trigger_label, teams_notify) are restored at the end, even on failure.
Decisions are recorded as "Claude (test run for Ali Faisal)". Refuses to run unless jira_write_mode is dry_run.
Cost: one full story (~0.7 M tokens) plus 4 extra AI calls (revisions and the rejected list).
"""
import base64
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = "http://localhost:5678/webhook"
ACTOR = "Claude (test run for Ali Faisal)"
RESULTS = []


def env():
    out = {}
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            out[k.strip()] = re.split(r"\s+#", v, maxsplit=1)[0].strip().strip("\"'")
    return out


ENV = env()


def psql(sql, db="sdlc"):
    out = subprocess.run(["docker", "compose", "exec", "-T", "postgres", "psql", "-U", "sdlc_admin", "-d", db, "-At",
                          "-F", "\t", "-c", sql], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True)
    return [line.split("\t") for line in out.stdout.strip().splitlines() if line]


def setting(key, value=None):
    if value is None:
        return psql(f"select value from sdlc.settings where key = '{key}'")[0][0]
    psql(f"update sdlc.settings set value = '{value}' where key = '{key}'")


def post(path, data, form=False, headers=None):
    body = urllib.parse.urlencode(data).encode() if form else json.dumps(data).encode()
    h = {"Content-Type": "application/x-www-form-urlencoded" if form else "application/json", **(headers or {})}
    req = urllib.request.Request(f"{HOOK}/{path}", data=body, headers=h, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def get(path):
    with urllib.request.urlopen(f"{HOOK}/{path}", timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def jira_labels(key):
    auth = base64.b64encode(f"{ENV['JIRA_EMAIL']}:{ENV['JIRA_API_TOKEN']}".encode()).decode()
    req = urllib.request.Request(f"{ENV['JIRA_BASE_URL'].rstrip('/')}/rest/api/3/issue/{key}?fields=labels,issuetype",
                                 headers={"Authorization": "Basic " + auth, "Accept": "application/json"})
    f = json.load(urllib.request.urlopen(req, timeout=60))["fields"]
    return f.get("labels") or [], f["issuetype"]["name"]


def check(name, ok, info=""):
    RESULTS.append((name, bool(ok)))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({info})" if info else ""), flush=True)
    return ok


class Watch:
    def __init__(self, key, limit):
        self.key, self.t0, self.limit = key, time.time(), limit
        self.last_exec = int(psql("select coalesce(max(id), 0) from execution_entity", "n8n")[0][0])

    def failed(self):
        return psql(f"select id, \"workflowId\" from execution_entity where id > {self.last_exec} "
                    f"and status in ('error', 'crashed') and \"workflowId\" <> 'swErrors0000001'", "n8n")

    def open_request(self, kind, version):
        """Wait until the given version of an artifact has an open review link; returns (token, subject_id)."""
        table = {"analysis": "analyses", "design": "designs", "backlog": "backlogs"}[kind]
        while time.time() - self.t0 < self.limit:
            bad = self.failed()
            if bad:
                sys.exit(f"Stopped: failed n8n executions {bad}")
            row = psql(f"select q.token, q.subject_id from sdlc.approval_requests q join sdlc.{table} t on t.id = q.subject_id "
                       f"where q.jira_key = '{self.key}' and q.subject_kind = '{kind}' and q.status = 'open' "
                       f"and t.version = {version}")
            if row:
                print(f"      {kind} v{version} ready for review after {int(time.time() - self.t0)}s", flush=True)
                return row[0]
            time.sleep(10)
        sys.exit(f"Timed out waiting for {kind} v{version}")

    def until(self, sql, want, what, wait=600):
        end = time.time() + wait
        while time.time() < end:
            got = psql(sql)
            if got and got[0][0] == want:
                return True
            if self.failed():
                sys.exit(f"Stopped: failed n8n executions {self.failed()}")
            time.sleep(5)
        print(f"      timed out waiting for {what}", flush=True)
        return False


def decide(token, decision, notes="", extra=None):
    status, html = post("sw-decide", {"token": token, "decision": decision, "actor": ACTOR, "actor_role": "tester",
                                      "notes": notes, **(extra or {})}, form=True)
    return html


def n_questions(analysis_id):
    return int(psql(f"select jsonb_array_length(coalesce(analysis->'questions', '[]')) from sdlc.analyses where id = {analysis_id}")[0][0])


def main():
    key = sys.argv[1].upper()
    limit = 60 * float(sys.argv[sys.argv.index("--timeout-min") + 1]) if "--timeout-min" in sys.argv else 60 * 60
    if setting("jira_write_mode") != "dry_run" or setting("specs_write_mode") != "dry_run":
        sys.exit("jira_write_mode and specs_write_mode must both be dry_run")
    if psql(f"select 1 from sdlc.stories where jira_key = '{key}'"):
        sys.exit(f"{key} was processed before; pick a story that is not in sdlc.stories")
    labels, itype = jira_labels(key)
    if itype != "Story" or not labels:
        sys.exit(f"{key} is a {itype} with labels {labels}; need a Story with at least one label")
    label = next((l for l in labels if not l.lower().startswith("ai-")), labels[0])
    saved = {k: setting(k) for k in ("auto_start", "trigger_label", "teams_notify", "auto_start_max")}
    print(f"{key}: test label '{label}'. Settings saved, will be restored: {saved}", flush=True)
    w = Watch(key, limit)
    try:
        setting("teams_notify", "false")   # no Teams messages to the team chat during the test
        secret = ENV["JIRA_EVENT_SECRET"]

        print("1. Jira signal", flush=True)
        st, _ = post("sw-jira-event", {"key": key})
        check("signal without secret is refused", st in (401, 403), f"HTTP {st}")
        st, _ = post("sw-jira-event", {"key": key}, headers={"X-Webhook-Secret": "wrong"})
        check("signal with a wrong secret is refused", st in (401, 403), f"HTTP {st}")
        setting("trigger_label", label)
        setting("auto_start", "false")
        st, _ = post("sw-jira-event", {"key": key}, headers={"X-Webhook-Secret": secret})
        time.sleep(15)
        check("auto_start off: accepted but nothing starts", st == 200 and not psql(
            f"select 1 from sdlc.stories where jira_key = '{key}'"), f"HTTP {st}")
        setting("auto_start_max", "1")
        setting("auto_start", "true")
        st, _ = post("sw-jira-event", {"key": key}, headers={"X-Webhook-Secret": secret})
        started = w.until(f"select 'yes' from sdlc.stories where jira_key = '{key}'", "yes", "the story to start", 120)
        setting("auto_start", "false")     # off again straight away: the 30-min catch-up must not start other stories
        check("auto_start on: the story starts by itself", st == 200 and started, f"HTTP {st}")
        m1_runs = lambda: int(psql(f"select count(*) from execution_entity where \"workflowId\" = 'swM1Analysis001' "
                                    f"and id > {w.last_exec}", "n8n")[0][0])
        before = m1_runs()
        setting("auto_start", "true")
        post("sw-jira-event", {"key": key}, headers={"X-Webhook-Secret": secret})
        time.sleep(20)
        setting("auto_start", "false")
        check("a second signal does not start it twice", m1_runs() == before, f"M1 executions {before} -> {m1_runs()}")

        print("2. M1 analysis: revise, then approve", flush=True)
        token, sid = w.open_request("analysis", 1)
        page = get(f"sw-review?token={token}")
        check("analysis review page offers Revise", 'value="revise"' in page)
        html = decide(token, "revise", "Test: please list the API endpoints affected and add one more risk.")
        check("analysis revise accepted", "Saved: revise" in html)
        token2, sid2 = w.open_request("analysis", 2)
        st1 = psql(f"select status from sdlc.analyses where id = {sid}")[0][0]
        check("analysis v1 marked rejected, v2 waiting", st1 == "rejected", f"v1 {st1}")
        check("old analysis link can't be used again", "already decided" in decide(token, "approved"))
        nq = n_questions(sid2)
        if nq:
            page = get(f"sw-review?token={token2}")
            check("review page has an answer box per question", page.count('name="answer_') == nq, f"{nq} questions")
            check("approve without answers is refused", "still has no answer" in decide(token2, "approved"))
            fields = {f"ai_decides_{i}": "on" for i in range(1, nq)} | {"answer_0": "Test answer: yes, in scope."}
            check("analysis v2 approved once every question is answered or ticked", "Saved: approved" in decide(token2, "approved", extra=fields))
            stored = psql(f"select jsonb_array_length(answers) from sdlc.analyses where id = {sid2}")[0][0]
            check("answers stored with the analysis", stored == str(nq), f"{stored} of {nq}")
        else:
            check("analysis v2 approved (no questions)", "Saved: approved" in decide(token2, "approved"))

        print("3. M3 design: revise, then approve", flush=True)
        token, sid = w.open_request("design", 1)
        if nq:
            check("design review page shows the team's answers", "Test answer: yes, in scope." in get(f"sw-review?token={token}"))
        check("design revise accepted", "Saved: revise" in decide(
            token, "revise", "Test: keep the existing endpoints, add pagination to the list endpoint."))
        token2, sid2 = w.open_request("design", 2)
        notes = psql(f"select coalesce(reviewer_notes, '') from sdlc.designs where id = {sid2}")[0][0]
        check("design v2 was made with the reviewer notes", "pagination" in notes)
        check("design v2 approved", "Saved: approved" in decide(token2, "approved"))

        print("4. M4 tasks: revise, then approve", flush=True)
        token, sid = w.open_request("backlog", 1)
        check("task list revise accepted", "Saved: revise" in decide(
            token, "revise", "Test: merge the two smallest frontend tasks and keep one QA task at the end."))
        token2, sid2 = w.open_request("backlog", 2)
        notes = psql(f"select coalesce(reviewer_notes, '') from sdlc.backlogs where id = {sid2}")[0][0]
        check("task list v2 was made with the reviewer notes", "QA task" in notes)
        check("task list v2 approved", "Saved: approved" in decide(token2, "approved"))
        done = w.until(f"select stage || '/' || status from sdlc.stories where jira_key = '{key}'", "done/done",
                       "the story to finish", 600)
        writes = psql(f"select kind, mode, count(*) from sdlc.jira_writes where jira_key = '{key}' group by 1, 2 order by 1")
        check("story finished; Jira writes recorded only as dry_run", done and writes and all(m == "dry_run" for _, m, _ in writes),
              ", ".join(f"{k}:{n}" for k, _, n in writes))

        print("5. Retry creates no duplicates", flush=True)
        n_before = int(psql(f"select count(*) from sdlc.jira_writes where jira_key = '{key}'")[0][0])
        v2 = psql(f"select version from sdlc.backlogs where id = {sid2}")[0][0]
        post("sw-m4-publish", {"key": key, "subject_id": int(sid2), "version": int(v2), "actor": ACTOR, "notes": ""})
        time.sleep(60)
        n_after = int(psql(f"select count(*) from sdlc.jira_writes where jira_key = '{key}'")[0][0])
        check("publishing the same task list again adds no Jira writes", n_before == n_after, f"{n_before} -> {n_after}")

        print("6. Reject stops the story", flush=True)
        post("sw-m4", {"key": key})
        token3, sid3 = w.open_request("backlog", 3)
        check("reject accepted", "Saved: rejected" in decide(token3, "rejected", "Test: reject"))
        time.sleep(30)
        story = psql(f"select status from sdlc.stories where jira_key = '{key}'")[0][0]
        b3 = psql(f"select status from sdlc.backlogs where id = {sid3}")[0][0]
        n_final = int(psql(f"select count(*) from sdlc.jira_writes where jira_key = '{key}'")[0][0])
        check("after reject: story cancelled, list rejected, nothing published",
              story == "cancelled" and b3 == "rejected" and n_final == n_after, f"story {story}, v3 {b3}, writes {n_final}")
    finally:
        for k, v in saved.items():
            setting(k, v)
        print(f"Settings restored: {saved}", flush=True)

    passed = sum(ok for _, ok in RESULTS)
    print(f"\n{passed}/{len(RESULTS)} checks passed in {int(time.time() - w.t0)}s")
    sys.exit(0 if passed == len(RESULTS) else 1)


if __name__ == "__main__":
    main()
