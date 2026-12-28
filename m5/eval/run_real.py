"""M5 real-code test: run our pipeline's AI tasks with the coding agent on real Starwall code, then compare with
what the developer actually committed.

Usage:
  python m5/eval/run_real.py SW-4228 (--backlog 9 | --jira-tasks SW-4322,SW-4323) --base 2938a6e4 --dev 935d99a0 [--repo SW-backend-core]
         [--tasks 1,2] [--timeout-min 25] [--skip-baseline]

Needs a local clone of the repo in C:/Users/Ali/m5-repos/<repo> (outside this project, never committed).

Steps
  1. Workspace = a Docker volume m5ws-<key> holding a plain snapshot of the code at --base (git archive, so NO history:
     the agent cannot look at the developer's later commit). One "start" commit is made so changes can be diffed.
  2. Dependencies are installed once, with internet, in a node:20 container (the agent never has internet).
  3. Baseline: TypeScript check + the full jest run on the untouched code (to know failures that were already there).
  4. Each AI task from sdlc.backlogs (BE tasks for --repo, in order) is given to OpenCode + DeepSeek in its locked
     container (network: adapter only). After each task the workspace is committed ("task N").
  5. Final checks: TypeScript, full jest (compared with the baseline), diff of all changes.
  6. Developer's diff (--base..--dev) is written next to it, with the file overlap.
Output: m5/eval/results/real-<key>-<stamp>/ (gitignored: it contains company code).
"""
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

M5 = Path(__file__).resolve().parent.parent
ROOT = M5.parent
EVAL = M5 / "eval"
LOG = EVAL / "logs" / "adapter-calls.jsonl"
REPOS = Path("C:/Users/Ali/m5-repos")
NODE_IMAGE = "node:20-bookworm-slim"
sys.path.insert(0, str(EVAL))
from run_eval import load_env  # noqa: E402


def run(cmd, cwd=M5, timeout=None, env=None, input_text=None):
    p = subprocess.run(cmd, cwd=cwd, input=input_text, stdin=None if input_text is not None else subprocess.DEVNULL,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env=env)
    return p.returncode, p.stdout + p.stderr


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def psql_json(sql):
    code, out = run(["docker", "compose", "exec", "-T", "postgres", "psql", "-U", "sdlc_admin", "-d", "sdlc", "-At", "-c", sql],
                    cwd=ROOT)
    if code:
        sys.exit(out)
    return json.loads(out.strip() or "null")


def node(vol, script, network=True, timeout=3600):
    """Run a shell script in node:20 with the workspace volume at /work (as uid 1000, like the agent)."""
    cmd = ["docker", "run", "--rm", "-u", "1000:1000", "-e", "HOME=/tmp", "-v", f"{vol}:/work", "-w", "/work/repo"]
    if not network:
        cmd += ["--network", "none"]
    return run(cmd + [NODE_IMAGE, "bash", "-c", script], timeout=timeout)


def jest_summary(out):
    m = re.search(r"Tests:\s+(.*)", out)
    s = re.search(r"Test Suites:\s+(.*)", out)
    failed = sorted(set(re.findall(r"^FAIL\s+(\S+)", out, flags=re.M)))
    return {"tests": m.group(1).strip() if m else "?", "suites": s.group(1).strip() if s else "?", "failed_suites": failed}


def checks(vol, out_dir, name):
    code_tsc, tsc = node(vol, "npx tsc -p tsconfig.build.json --noEmit 2>&1 | tail -60; echo TSC_EXIT=${PIPESTATUS[0]}",
                         network=False, timeout=1200)
    _, jest = node(vol, "npx jest --ci --silent 2>&1 | tail -400", network=False, timeout=3600)
    (out_dir / f"{name}-tsc.txt").write_text(tsc, encoding="utf-8")
    (out_dir / f"{name}-jest.txt").write_text(jest, encoding="utf-8")
    ok = "TSC_EXIT=0" in tsc
    return {"tsc_ok": ok, "tsc_errors": len(re.findall(r"error TS\d+", tsc)), **jest_summary(jest)}


def main():
    key = sys.argv[1].upper()
    base, dev = arg("--base"), arg("--dev")
    backlog_id = int(arg("--backlog")) if arg("--backlog") else None
    repo_name = arg("--repo", "SW-backend-core")
    limit = 60 * float(arg("--timeout-min", "25"))
    src = REPOS / repo_name
    vol = f"m5ws-{key.lower()}"
    e = load_env()
    env = {**os.environ, "WORKER_URL": e["CLOUDFLARE_WORKER_URL"], "WORKER_KEY": e["CLOUDFLARE_WORKER_KEY"], "MSYS_NO_PATHCONV": "1"}

    if arg("--jira-tasks"):  # the developers' own Jira tasks instead of our pipeline's tasks
        sys.path.insert(0, str(ROOT / "tools"))
        from compare_tasks import jira_get
        tasks = []
        for k in arg("--jira-tasks").split(","):
            f = jira_get(e, f"/rest/api/2/issue/{k}?fields=summary,description")["fields"]
            tasks.append({"title": f"{k} {f['summary']}", "description": f.get("description") or "", "points": None})
    else:
      tasks = psql_json(f"select coalesce(json_agg(t order by n), '[]') from sdlc.backlogs b, "
                      f"jsonb_array_elements(b.backlog->'tasks') with ordinality x(t, n) "
                      f"where b.id = {backlog_id} and b.jira_key = '{key}' and t->>'domain' = 'BE' and t->>'repo' = '{repo_name}'")
    if arg("--tasks"):
        tasks = [tasks[int(i) - 1] for i in arg("--tasks").split(",")]
    if not tasks:
        sys.exit("no BE tasks for that repo in that backlog")

    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    out_dir = EVAL / "results" / f"real-{key}-{'devtasks' if arg('--jira-tasks') else 'ai'}-{stamp}"
    out_dir.mkdir(parents=True)
    print(f"{key}: {len(tasks)} AI tasks, base {base[:8]}, developer commit {dev[:8]} -> {out_dir}", flush=True)

    # 1+2. Workspace: snapshot without history, start commit, dependencies.
    run(["docker", "volume", "rm", "-f", vol])
    run(["docker", "volume", "create", vol])
    code, out = run(["docker", "run", "--rm", "-v", f"{vol}:/work", NODE_IMAGE, "sh", "-c",
                     "mkdir -p /work/repo && chown -R 1000:1000 /work"])
    archive = subprocess.run(["git", "-C", str(src), "archive", "--format=tar", base], capture_output=True, check=True).stdout
    p = subprocess.run(["docker", "run", "--rm", "-i", "-u", "1000:1000", "-v", f"{vol}:/work", NODE_IMAGE,
                        "tar", "-x", "-C", "/work/repo"], input=archive, capture_output=True)
    if p.returncode:
        sys.exit(p.stderr.decode()[-2000:])
    print("installing dependencies (yarn) ...", flush=True)
    t0 = time.time()
    code, out = node(vol, """set -e
node .yarn/releases/yarn-*.cjs install --immutable 2>&1 | tail -15
""", timeout=3600)
    (out_dir / "install.txt").write_text(out, encoding="utf-8")
    if code:
        sys.exit("yarn install failed:\n" + out[-3000:])
    print(f"  done in {int(time.time() - t0)}s", flush=True)
    # git for diffs: use the agent image (has git) to make the start commit
    agent_git = ["python", str(M5 / "dc.py"), "--profile", "agent", "run", "--rm", "--no-deps", "-T",
                 "-v", f"{vol}:/work", "-w", "/work/repo", "--entrypoint", "sh", "opencode", "-c"]
    run(["python", str(M5 / "dc.py"), "--profile", "agent", "build", "-q"], timeout=900)
    code, out = run(agent_git + ["git init -q && git add -A && git commit -qm start && git log --oneline | head -1"])
    if code:
        sys.exit("git init failed: " + out)

    # 3. Baseline.
    if "--skip-baseline" not in sys.argv:
        print("baseline checks (tsc + full jest) ...", flush=True)
        baseline = checks(vol, out_dir, "baseline")
        print(f"  baseline: tsc {'ok' if baseline['tsc_ok'] else 'FAIL'}, tests {baseline['tests']}", flush=True)
    else:
        baseline = {}

    # 4. Agent, task by task.
    run(["python", str(M5 / "dc.py"), "up", "-d", "adapter"], timeout=120)
    LOG.parent.mkdir(exist_ok=True)
    rows = []
    for i, t in enumerate(tasks, 1):
        ac = "\n".join(f"- {a}" for a in t.get("acceptance_criteria") or [])
        files = "\n".join(f"- {f}" for f in t.get("files") or [])
        notes = "\n".join(f"- {n}" for n in t.get("design_notes") or [])
        prompt = (f"You are a backend developer on this NestJS repository. Implement this Jira task.\n\n"
                  f"Task: {t['title']}\n\n{t.get('description', '')}\n\n"
                  f"Acceptance criteria:\n{ac or '- (none given)'}\n\n"
                  f"Files the design expects you to touch (a guide, not a rule):\n{files or '- (none given)'}\n"
                  + (f"\nDesign notes:\n{notes}\n" if notes else "")
                  + "\nRules:\n- Read CLAUDE.md first and follow its conventions.\n"
                  "- Earlier tasks of the same story may already be done in this repository; build on them.\n"
                  "- Add or update unit tests (*.spec.ts) for what you change. Run them with `npx jest <path>` and "
                  "type-check with `npx tsc -p tsconfig.build.json --noEmit`. There is no internet and no database.\n"
                  "- If a database table or column is needed, write the SQL in your summary (the team runs SQL by hand); "
                  "do not add migration tooling.\n"
                  "- Do not ask questions; make reasonable choices and finish the task. Do not commit.")
        calls_before = len(LOG.read_text(encoding="utf-8").splitlines()) if LOG.exists() else 0
        print(f"task {i}/{len(tasks)}: {t['title'][:90]} ...", flush=True)
        t0 = time.time()
        try:
            code, agent_out = run(["python", str(M5 / "dc.py"), "--profile", "agent", "run", "--rm", "-T",
                                   "-v", f"{vol}:/work", "-w", "/work/repo", "opencode",
                                   "opencode", "run", "--standalone", "--auto", "--archived",
                                   "--model", "starwall/deepseek-v4.1-flash", prompt], timeout=limit)
        except subprocess.TimeoutExpired:
            code, agent_out = -1, f"timed out after {int(limit)}s"
        secs = int(time.time() - t0)
        (out_dir / f"task{i}-agent-output.txt").write_text(agent_out, encoding="utf-8")
        calls = [json.loads(x) for x in (LOG.read_text(encoding="utf-8").splitlines()[calls_before:] if LOG.exists() else [])]
        _, stat = run(agent_git + [f"git add -A && git commit -qm 'task {i}' --allow-empty && git show --stat --format= HEAD | tail -1"])
        row = {"task": i, "title": t["title"], "points": t.get("points"), "agent_exit": code, "seconds": secs,
               "calls": len(calls), "prompt_tokens": sum(c.get("prompt_tokens", 0) for c in calls),
               "completion_tokens": sum(c.get("completion_tokens", 0) for c in calls), "changes": stat.strip() or "no changes"}
        rows.append(row)
        print(f"  exit {code}, {secs}s, {row['calls']} AI calls, {row['prompt_tokens']:,} in / {row['completion_tokens']:,} out, "
              f"{row['changes']}", flush=True)

    # 5. Final checks + AI diff.
    print("final checks (tsc + full jest) ...", flush=True)
    final = checks(vol, out_dir, "final")
    _, ai_diff = run(agent_git + ["git diff $(git rev-list --max-parents=0 HEAD) HEAD -- . ':(exclude)yarn.lock'"])
    _, ai_files = run(agent_git + ["git diff --numstat $(git rev-list --max-parents=0 HEAD) HEAD"])
    (out_dir / "ai.diff").write_text(ai_diff, encoding="utf-8")

    # 6. Developer diff.
    _, dev_diff = run(["git", "-C", str(src), "diff", base, dev])
    _, dev_files = run(["git", "-C", str(src), "diff", "--numstat", base, dev])
    (out_dir / "developer.diff").write_text(dev_diff, encoding="utf-8")

    def numstat(text):
        res = {}
        for line in text.splitlines():
            parts = line.split("\t")
            if len(parts) == 3:
                a, d, f = parts
                res[f] = (int(a) if a.isdigit() else 0, int(d) if d.isdigit() else 0)
        return res
    ai_n, dev_n = numstat(ai_files), numstat(dev_files)
    both = sorted(set(ai_n) & set(dev_n))
    summary = {"key": key, "backlog": backlog_id, "base": base, "dev": dev, "repo": repo_name, "tasks": rows,
               "baseline": baseline, "final": final,
               "ai_files": ai_n, "dev_files": dev_n, "same_files": both,
               "ai_lines": sum(a + d for a, d in ai_n.values()), "dev_lines": sum(a + d for a, d in dev_n.values())}
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nAI: {len(ai_n)} files, {summary['ai_lines']} lines changed | developer: {len(dev_n)} files, "
          f"{summary['dev_lines']} lines | same files: {len(both)}")
    print(f"final: tsc {'ok' if final['tsc_ok'] else 'FAIL (%d errors)' % final['tsc_errors']}, tests {final['tests']}")
    print(f"results: {out_dir}")


if __name__ == "__main__":
    main()
