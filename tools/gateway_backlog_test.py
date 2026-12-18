"""Test a gateway change on one story's task list, without touching the live service or the database.

Usage:  python tools/gateway_backlog_test.py SW-4229 [--url http://localhost:8085]

Sends exactly what M4 sends to /generate-backlog (the story's latest APPROVED design, from sdlc),
to the given gateway (default: the local test gateway), and prints the new task titles next to the
titles of the last task list the live gateway made. Nothing is saved; the result goes to
reports/<KEY>-gateway-test.json.
"""
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def env_value(name):
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith(name + "="):
            return re.split(r"\s+#", line.split("=", 1)[1], maxsplit=1)[0].strip().strip("\"'")
    sys.exit(f"{name} is not in .env")


def psql(sql):
    out = subprocess.run(["docker", "compose", "exec", "-T", "postgres", "psql", "-U", "sdlc_admin", "-d", "sdlc",
                          "-At", "-c", sql], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True)
    return out.stdout.strip()


def main():
    key = sys.argv[1].upper()
    url = sys.argv[sys.argv.index("--url") + 1] if "--url" in sys.argv else "http://localhost:8085"
    c = json.loads(psql(f"select sdlc.backlog_context('{json.dumps({'key': key})}'::jsonb)"))
    body = {"key": c["key"], "title": c["title"], "repos": c["repos"], "design": c["design"],
            "story": c["snapshot"]["description"], "figma": c["figma_text"],
            "previous_backlog": {}, "reviewer_notes": ""}
    old = psql(f"select backlog from sdlc.backlogs where jira_key = '{key}' order by version desc limit 1")
    old_tasks = json.loads(old)["tasks"] if old else []

    t0 = time.time()
    req = urllib.request.Request(url.rstrip("/") + "/generate-backlog", data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "X-Api-Key": env_value("GATEWAY_API_KEY")})
    try:
        with urllib.request.urlopen(req, timeout=400) as r:
            res = json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:500]}")
    out = ROOT / "reports" / f"{key}-gateway-test.json"
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")

    new_tasks = res["backlog"]["tasks"]
    print(f"{key}: {res.get('model')} in {int(time.time() - t0)}s, tokens in/out "
          f"{res.get('input_tokens')}/{res.get('output_tokens')}; saved {out.name}\n")
    print(f"NEW titles ({len(new_tasks)} tasks, {sum(t['points'] for t in new_tasks)} pts):")
    for i, t in enumerate(new_tasks, 1):
        print(f"  {i:2}. [{t['points']}] {t['title']}")
    print(f"\nPREVIOUS titles from the live gateway ({len(old_tasks)} tasks):")
    for i, t in enumerate(old_tasks, 1):
        print(f"  {i:2}. [{t['points']}] {t['title']}")
    if res.get("warnings"):
        print("\nWarnings:\n  " + "\n  ".join(w[:200] for w in res["warnings"]))


if __name__ == "__main__":
    main()
