"""Download the AI guidance files (CLAUDE.md, .ai-review/context.md, README, ...) of every Starwall repo
through the docs collector Lambda, save them under repo-docs/<date>/<repo>/..., and print a short check per repo.

Usage:  python tools/collect_repo_docs.py [repo ...]
Needs DOCS_COLLECTOR_URL and GATEWAY_API_KEY in .env. Reads each repo's default branch (read-only).
"""
import json
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_env():
    env = {}
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = re.split(r"\s+#", v, maxsplit=1)[0].strip().strip("\"'")
    return env


def check(text):
    """Rough checks for the sections the refresh prompt asked for."""
    t = text.lower()
    return {
        "feature map": bool(re.search(r"feature map|where things live|feature.*folder|module map", t)),
        "commands": bool(re.search(r"npm (run|test|start)|yarn |npx |pnpm ", t)),
        "keep updated rule": bool(re.search(r"keep(ing)? this file (current|updated|up to date)|update (this file|claude\.md)", t)),
        "paths": len(set(re.findall(r"\b(?:src|apps|libs|app|server)/[\w./-]+", text))),
    }


def main():
    env = load_env()
    body = json.dumps({"repos": sys.argv[1:]} if sys.argv[1:] else {}).encode()
    req = urllib.request.Request(env["DOCS_COLLECTOR_URL"], data=body, method="POST",
                                 headers={"Content-Type": "application/json", "X-Api-Key": env["GATEWAY_API_KEY"]})
    with urllib.request.urlopen(req, timeout=300) as r:
        data = json.loads(r.read().decode("utf-8"))
    out = ROOT / "repo-docs" / date.today().isoformat()
    rows = []
    for repo, info in data["repos"].items():
        for path, content in info.get("files", {}).items():
            f = out / repo / path
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(content if isinstance(content, str) else json.dumps(content), encoding="utf-8")
        files = info.get("files", {})
        cm = next((files[p] for p in ("CLAUDE.md", ".claude/CLAUDE.md") if p in files), None)
        ctx = files.get(".ai-review/context.md")
        c = check(cm) if cm else {}
        rows.append((repo, info.get("branch"), (info.get("commit") or "")[:8],
                     f"{len(cm):,}" if cm else "missing", f"{len(ctx):,}" if ctx else "missing",
                     "yes" if c.get("feature map") else "no", "yes" if c.get("commands") else "no",
                     "yes" if c.get("keep updated rule") else "no", c.get("paths", 0),
                     "; ".join(info.get("errors", []))))
    head = ("repo", "branch", "commit", "CLAUDE.md chars", "context.md chars", "feature map", "commands",
            "keep-updated rule", "paths named", "errors")
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(str(x) for x in row) + " |" for row in rows]
    (out / "SUMMARY.md").write_text(f"# Repo guidance files, {date.today()}\n\n" + "\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nSaved to {out}")


if __name__ == "__main__":
    main()
