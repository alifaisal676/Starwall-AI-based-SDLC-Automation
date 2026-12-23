"""Run the M5 practice tasks with a coding agent and score the results.

Usage (from the repo root or m5/):  python m5/eval/run_eval.py [T1 T2 ...] [--timeout-min 20]

For each task:
  1. copy m5/practice-repo into a fresh folder (a git repo with one commit)
  2. run the agent (OpenCode + DeepSeek via the adapter) inside its container on that folder, with the task brief
  3. score it: the repo's own tests (including the agent's new tests), the hidden check (m5/eval/checks/<id>.check.js,
     never shown to the agent), files changed, AI calls/tokens (from the adapter log) and time
Writes m5/eval/results/<stamp>/SCORES.md (+ each task's final repo and agent output) and prints a summary.
The agent only ever sees the practice repo copy. Nothing is pushed anywhere.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

M5 = Path(__file__).resolve().parent.parent
ROOT = M5.parent
EVAL = M5 / "eval"
LOG = EVAL / "logs" / "adapter-calls.jsonl"


def load_env():
    env = {}
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = re.split(r"\s+#", v, maxsplit=1)[0].strip().strip("\"'")
    return env


def run(cmd, cwd=M5, timeout=None, env=None):
    p = subprocess.run(cmd, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=timeout, env=env)
    return p.returncode, p.stdout + p.stderr


def docker_path(p: Path) -> str:
    return str(p.resolve()).replace("\\", "/")


def node_test(repo: Path, target: str, env):
    """Run node --test inside the agent image (Node is not installed on the host). Returns (passed, failed, output)."""
    code, out = run(["docker", "compose", "--profile", "agent", "run", "--rm", "--no-deps", "-T",
                     "-v", f"{docker_path(repo)}:/work", "--entrypoint", "node", "opencode",
                     "--test", "--test-reporter=tap", target], env=env, timeout=300)
    passed = sum(int(n) for n in re.findall(r"^(?:ℹ|#) pass (\d+)", out, flags=re.M))
    failed = sum(int(n) for n in re.findall(r"^(?:ℹ|#) fail (\d+)", out, flags=re.M))
    if passed == 0 and failed == 0 and code != 0:
        failed = 1  # crashed before any test ran (syntax error, missing export, ...)
    return passed, failed, out


def main():
    args = [a for a in sys.argv[1:]]
    limit = 60 * float(args[args.index("--timeout-min") + 1]) if "--timeout-min" in args else 20 * 60
    wanted = [a.upper() for a in args if re.fullmatch(r"[Tt]\d+", a)]
    tasks = [t for t in json.loads((EVAL / "tasks.json").read_text(encoding="utf-8")) if not wanted or t["id"] in wanted]
    e = load_env()
    env = {**os.environ, "WORKER_URL": e["CLOUDFLARE_WORKER_URL"], "WORKER_KEY": e["CLOUDFLARE_WORKER_KEY"],
           "MSYS_NO_PATHCONV": "1"}
    code, out = run(["docker", "compose", "--profile", "agent", "build", "-q"], env=env, timeout=900)
    if code:
        sys.exit("build failed:\n" + out[-2000:])
    run(["docker", "compose", "up", "-d", "adapter"], env=env, timeout=120)

    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    out_dir = EVAL / "results" / stamp
    out_dir.mkdir(parents=True)
    LOG.parent.mkdir(exist_ok=True)
    rows = []
    for t in tasks:
        tid = t["id"]
        repo = out_dir / tid / "repo"
        shutil.copytree(M5 / "practice-repo", repo)
        for c in (["git", "init", "-q"], ["git", "add", "-A"],
                  ["git", "-c", "user.name=setup", "-c", "user.email=setup@example.invalid", "commit", "-qm", "start"]):
            run(c, cwd=repo)
        prompt = (f"Task: {t['title']}\n\n{t['brief']}\n\n"
                  "Work in this repository only. Read CLAUDE.md first and follow its conventions. "
                  "Run `npm test` before you finish and make sure it passes. Do not ask questions; "
                  "make reasonable choices and finish the task.")
        calls_before = len(LOG.read_text(encoding="utf-8").splitlines()) if LOG.exists() else 0
        print(f"{tid}: running the agent ...", flush=True)
        t0 = time.time()
        try:
            code, agent_out = run(["docker", "compose", "--profile", "agent", "run", "--rm", "-T",
                                   "-v", f"{docker_path(repo)}:/work", "opencode",
                                   "opencode", "run", "--standalone", "--auto", "--archived", "--model", "starwall/deepseek-v4.1-flash", prompt],
                                  env=env, timeout=limit)
        except subprocess.TimeoutExpired:
            code, agent_out = -1, f"timed out after {int(limit)}s"
        secs = int(time.time() - t0)
        (out_dir / tid / "agent-output.txt").write_text(agent_out, encoding="utf-8")
        calls = [json.loads(x) for x in (LOG.read_text(encoding="utf-8").splitlines()[calls_before:] if LOG.exists() else [])]
        shutil.copy(EVAL / "checks" / f"{tid}.check.js", repo / f"__check_{tid}.js")
        own_p, own_f, own_out = node_test(repo, "test/**/*.test.js", env)
        chk_p, chk_f, chk_out = node_test(repo, f"__check_{tid}.js", env)
        (repo / f"__check_{tid}.js").unlink()
        (out_dir / tid / "tests.txt").write_text(own_out + "\n\n===== hidden check =====\n" + chk_out, encoding="utf-8")
        run(["git", "add", "-A"], cwd=repo)
        _, stat = run(["git", "diff", "--cached", "--stat", "HEAD"], cwd=repo)
        _, diff = run(["git", "diff", "--cached", "HEAD"], cwd=repo)
        (out_dir / tid / "changes.diff").write_text(diff, encoding="utf-8")
        new_tests = len(re.findall(r"^\+\s*test\(", diff, flags=re.M))
        row = {"id": tid, "title": t["title"], "agent_exit": code, "seconds": secs, "calls": len(calls),
               "prompt_tokens": sum(c["prompt_tokens"] for c in calls),
               "completion_tokens": sum(c["completion_tokens"] for c in calls),
               "own_pass": own_p, "own_fail": own_f, "check_pass": chk_p, "check_fail": chk_f,
               "new_tests": new_tests, "files": (stat.strip().splitlines() or ["no changes"])[-1].strip()}
        rows.append(row)
        verdict = "PASS" if chk_f == 0 and chk_p > 0 and own_f == 0 else "FAIL"
        print(f"{tid}: {verdict}  hidden check {chk_p}/{chk_p + chk_f}, repo tests {own_p}/{own_p + own_f}, "
              f"{row['calls']} AI calls, {row['prompt_tokens']:,} in / {row['completion_tokens']:,} out tokens, {secs}s", flush=True)

    lines = [f"# M5 Track A: OpenCode + DeepSeek, practice tasks ({stamp})", "",
             "| Task | Result | Hidden check | Repo tests (incl. new) | New tests | AI calls | Tokens in / out | Time | Changes |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        ok = r["check_fail"] == 0 and r["check_pass"] > 0 and r["own_fail"] == 0
        lines.append(f"| {r['id']} {r['title']} | {'✅ pass' if ok else '❌ fail'} | {r['check_pass']}/{r['check_pass'] + r['check_fail']} | "
                     f"{r['own_pass']}/{r['own_pass'] + r['own_fail']} | {r['new_tests']} | {r['calls']} | "
                     f"{r['prompt_tokens']:,} / {r['completion_tokens']:,} | {r['seconds']}s | {r['files']} |")
    tot_in, tot_out = sum(r["prompt_tokens"] for r in rows), sum(r["completion_tokens"] for r in rows)
    lines += ["", f"Total: {sum(1 for r in rows if r['check_fail'] == 0 and r['check_pass'] > 0 and r['own_fail'] == 0)}/{len(rows)} tasks pass, "
              f"{tot_in:,} input / {tot_out:,} output tokens.", "",
              "Each task folder has `changes.diff` (what the agent changed), `tests.txt` and `agent-output.txt`."]
    (out_dir / "SCORES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out_dir / "scores.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    print(f"\nScore sheet: {out_dir / 'SCORES.md'}")


if __name__ == "__main__":
    main()
