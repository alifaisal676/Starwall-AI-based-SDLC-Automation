"""Check how trustworthy the file paths in a story's AI design and tasks are, run by run.

Usage:  python tools/path_check.py SW-4228 [--label "before" --label "after"]
For every run of the story (one batch of code findings), takes the design and task list made from it and sorts each
file path into:
  verified   the code finder actually opened this file in that repo (so it exists)
  in docs    not opened, but the repo's CLAUDE.md names it (repo-docs/<latest>/<repo>/...)
  new        the design says it is a new file (folder checked separately: existing folder or not)
  unverified an existing file nobody opened or documented: a possible guess
  wrong repo the path was opened in a different repo than the one the design names
Writes reports/<KEY>-path-check.md and prints it.
"""
import json
import subprocess
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent


def q(sql):
    out = subprocess.run(["docker", "compose", "exec", "-T", "postgres", "psql", "-U", "sdlc_admin", "-d", "sdlc", "-At",
                          "-c", sql], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout
    return [json.loads(line) for line in out.splitlines() if line.strip()]


def doc_text():
    base = sorted(p for p in (ROOT / "repo-docs").glob("*") if p.is_dir())
    texts = {}
    for d in base:  # later folders (dates, manual) override earlier ones
        for f in d.glob("*/**/*.md"):
            repo = f.relative_to(d).parts[0]
            texts[repo] = texts.get(repo, "") + "\n" + f.read_text(encoding="utf-8", errors="replace")
    return texts


def norm(p):
    return (p or "").strip().lstrip("./").split(":")[0].split("#")[0]


def main():
    key = sys.argv[1].upper()
    labels = [a for i, a in enumerate(sys.argv) if i and sys.argv[i - 1] == "--label"]
    docs = doc_text()
    finds = q(f"""select row_to_json(t) from (select repo, branch, commit_id, findings, created_at
                 from sdlc.code_findings where jira_key='{key}' order by created_at) t""")
    designs = q(f"""select row_to_json(t) from (select version, status, repos, design, created_at
                   from sdlc.designs where jira_key='{key}' order by created_at) t""")
    backlogs = q(f"""select row_to_json(t) from (select version, status, backlog, created_at
                    from sdlc.backlogs where jira_key='{key}' order by created_at) t""")
    from datetime import datetime
    ts = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
    batches = []
    for f in finds:  # repos of one run are saved together (within seconds)
        if batches and (ts(f["created_at"]) - ts(batches[-1]["at"])).total_seconds() < 120:
            batches[-1]["repos"][f["repo"]] = f
        else:
            batches.append({"at": f["created_at"], "repos": {f["repo"]: f}})
    for i, b in enumerate(batches):
        end = batches[i + 1]["at"] if i + 1 < len(batches) else "9999"
        ds = [d for d in designs if b["at"] < d["created_at"] < end]
        bs = [x for x in backlogs if b["at"] < x["created_at"] < end]
        pick = lambda xs: next((x for x in reversed(xs) if x["status"] == "approved"), xs[-1] if xs else None)
        b["design"], b["backlog"] = pick(ds), pick(bs)

    def classify(path, repo, b):
        p = norm(path)
        read = {r: {norm(x) for x in f["findings"].get("files_read", [])} for r, f in b["repos"].items()}
        if p in read.get(repo, set()):
            return "verified"
        if any(p in s for r, s in read.items() if r != repo):
            return "wrong repo"
        if p and p in docs.get(repo, ""):
            return "in docs"
        return "unverified"

    lines = [f"# {key}: how trustworthy are the file paths? (one section per run)", "",
             "verified = the code finder opened the file · in docs = named in the repo's CLAUDE.md · "
             "new = a file the design creates · unverified = an existing file nobody opened or documented (possible guess)", ""]
    summary = []
    for i, b in enumerate(batches):
        name = labels[i] if i < len(labels) else f"run {i + 1}"
        src = ", ".join(f"{r} @ {f['branch'][:12]} ({(f['commit_id'] or '')[:8]})" for r, f in b["repos"].items())
        lines += [f"## {name}: {b['at'][:16]}", "", f"Code read from: {src}", ""]
        counts, rows = {}, []
        items = []
        if b["design"]:
            for c in b["design"]["design"].get("changes", []):
                items.append(("design", c.get("repo", ""), c.get("path", ""), c.get("change", "")))
        if b["backlog"]:
            for t in b["backlog"]["backlog"].get("tasks", []):
                for fp in t.get("files", []) or []:
                    items.append(("task", t.get("repo", ""), fp if isinstance(fp, str) else fp.get("path", ""), ""))
        seen = set()
        for where, repo, path, change in items:
            k = (repo, norm(path))
            if k in seen or not norm(path):
                continue
            seen.add(k)
            if (change or "").lower() in ("new", "add", "create", "added"):
                folder = str(PurePosixPath(norm(path)).parent)
                known = any(folder and (folder + "/") in norm(x) + "/" for f in b["repos"].values()
                            for x in f["findings"].get("files_read", [])) or folder in docs.get(repo, "")
                cls = "new (existing folder)" if known else "new (new folder)"
            else:
                cls = classify(path, repo, b)
            counts[cls] = counts.get(cls, 0) + 1
            rows.append(f"| {where} | {repo} | `{norm(path)}` | {cls} |")
        existing = sum(counts.get(k, 0) for k in ("verified", "in docs", "unverified", "wrong repo"))
        trusted = counts.get("verified", 0) + counts.get("in docs", 0)
        pct = f"{100 * trusted // existing}%" if existing else "n/a"
        summary.append((name, len(seen), existing, trusted, pct, counts.get("unverified", 0), counts.get("wrong repo", 0),
                        counts.get("new (existing folder)", 0), counts.get("new (new folder)", 0),
                        ", ".join(sorted(b["repos"]))))
        lines += ["| where | repo | path | check |", "|---|---|---|---|"] + rows + [""]
    head = ["| run | paths | existing-file paths | trusted (verified + in docs) | trusted % | unverified | wrong repo | "
            "new in existing folder | new in new folder | repos |", "|" + "---|" * 10]
    head += ["| " + " | ".join(str(x) for x in s) + " |" for s in summary]
    report = lines[:4] + ["## Summary", ""] + head + [""] + lines[4:]
    out = ROOT / "reports" / f"{key}-path-check.md"
    out.write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(head))
    print(f"\nFull report: {out}")


if __name__ == "__main__":
    main()
