"""Data for an "AI tasks vs team tasks" comparison report (read-only toward Jira).

Usage:  python tools/compare_tasks.py SW-3480 [--backlog-version N]

Collects
  * the team's tasks: issues linked to the story with "relates to" that are NOT ai-generated,
  * the AI task list: the latest (or given) version in sdlc.backlogs,
groups both by area (Backend / UI / Frontend / Mobile / QA / Other) and writes
reports/<KEY>-AI-vs-Team-data.md with the "numbers" table and both task lists.
The task-by-task matching column is left for a human (or an AI pass) to fill in.
"""
import base64
import json
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_env():
    env = {}
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = re.split(r"\s+#", v, maxsplit=1)[0].strip().strip('"\'')  # drop inline comments/quotes
    return env


def jira_get(env, path):
    auth = base64.b64encode(f"{env['JIRA_EMAIL']}:{env['JIRA_API_TOKEN']}".encode()).decode()
    req = urllib.request.Request(env["JIRA_BASE_URL"].rstrip("/") + path,
                                 headers={"Authorization": f"Basic {auth}", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def psql(sql):
    out = subprocess.run(["docker", "compose", "exec", "-T", "postgres", "psql", "-U", "sdlc_admin", "-d", "sdlc",
                          "-At", "-c", sql], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True)
    return out.stdout.strip()


# ---------------------------------------------------------------- old report (Documents/<KEY>-AI-vs-Team-Tasks.docx)
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def docx_lines(path):
    import zipfile
    from xml.etree import ElementTree as ET
    root = ET.fromstring(zipfile.ZipFile(path).read("word/document.xml"))
    text = lambda el: "".join(t.text or "" for t in el.iter(W + "t"))
    out = []
    for el in root.find(W + "body"):
        if el.tag == W + "p" and text(el).strip():
            out.append(text(el))
        elif el.tag == W + "tbl":
            for tr in el.iter(W + "tr"):
                out.append("| " + " | ".join(" / ".join(text(p) for p in tc.iter(W + "p") if text(p).strip())
                                              for tc in tr.iter(W + "tc")) + " |")
    return out


def old_report(key):
    path = ROOT / "Documents" / f"{key}-AI-vs-Team-Tasks.docx"
    if not path.exists():
        return None
    lines = docx_lines(path)
    tasks = []
    for line in lines:
        m = re.match(r"^AI-(\d+)\s+(.+?)\s{2,}(\d+)\s*pts?(?:\s*·\s*(\S+))?\s*$", line)
        if m:
            tasks.append({"n": int(m[1]), "title": m[2].strip(), "points": int(m[3]), "repo": m[4] or "",
                          "area": area_of(m[2])})
    date_line = next((l for l in lines[:3] if "Prepared by" in l), "")
    return {"path": path.name, "tasks": tasks, "date": date_line.split("·")[1].strip() if "·" in date_line else ""}


def words(t):
    t = re.sub(r"^(BE|FE|Web|CST|QA|Mobile|Marketplace|\[UI\])\s*:?\s*(BackOffice\s*=>\s*)?", "", t, flags=re.I)
    return {w for w in re.findall(r"[a-z0-9]+", t.lower()) if len(w) > 2 and w not in STOP}


STOP = {"and", "the", "for", "with", "from", "into", "add", "new", "page", "screen", "task", "api", "endpoint", "endpoints"}


def best_match(task, others):
    a = words(task["title"])
    scored = []
    for o in others:
        b = words(o["title"])
        j = len(a & b) / max(1, len(a | b)) + (0.15 if o["area"] == task["area"] else 0)
        scored.append((j, o))
    scored.sort(key=lambda x: -x[0])
    return scored[0] if scored else (0, None)


def area_of(title, domain=""):
    t = f"{domain} {title}".lower()
    if re.search(r"\bqa\b|test plan|testing", t):
        return "QA"
    if "mobile" in t or "react native" in t:
        return "Mobile"
    if t.strip().startswith("ui") or "[ui]" in t or re.search(r"\bui\b|design screen|figma", t):
        return "UI"
    if re.search(r"\bbe\b|backend|api|endpoint|migration|service", t):
        return "Backend"
    if re.search(r"\bfe\b|frontend|web:|cst:|backoffice|back office|marketplace|angular|screen|page", t):
        return "Frontend"
    return "Other"


def team_tasks(env, key):
    fields = "summary,issuetype,status,labels,created,assignee," + env.get("STORY_POINTS_FIELD", "customfield_10016")
    jql = f'issue in linkedIssues("{key}", "relates to") ORDER BY key'
    tasks, token = [], None
    while True:
        q = {"jql": jql, "fields": fields, "maxResults": 100}
        if token:
            q["nextPageToken"] = token
        data = jira_get(env, "/rest/api/3/search/jql?" + urllib.parse.urlencode(q))
        for it in data.get("issues", []):
            f = it["fields"]
            if any(l.startswith("ai-") for l in f.get("labels") or []):
                continue  # tasks created by the old AI tool are not the human baseline
            tasks.append({
                "key": it["key"], "title": f["summary"], "type": f["issuetype"]["name"],
                "status": f["status"]["name"], "points": f.get("customfield_10016"),
                "created": (f.get("created") or "")[:10],
                "assignee": (f.get("assignee") or {}).get("displayName", ""),
            })
        token = data.get("nextPageToken")
        if data.get("isLast", True) or not token:
            break
    for t in tasks:
        t["area"] = area_of(t["title"])
    return tasks


def ai_tasks(key, version=None):
    cond = f"and version = {int(version)}" if version else ""
    raw = psql(f"select json_build_object('id', id, 'version', version, 'status', status, 'backlog', backlog) "
               f"from sdlc.backlogs where jira_key = '{key}' {cond} order by version desc limit 1")
    if not raw:
        sys.exit(f"No AI task list in sdlc.backlogs for {key}")
    b = json.loads(raw)
    tasks = []
    for i, t in enumerate(b["backlog"]["tasks"], 1):
        tasks.append({"n": i, "title": t["title"], "domain": t.get("domain", ""), "repo": t.get("repo", ""),
                      "points": t.get("points"), "size": t.get("size"), "area": area_of(t["title"], t.get("domain", ""))})
    return b, tasks


def totals(tasks):
    by = defaultdict(lambda: [0, 0, 0])  # tasks, points, tasks without points
    for t in tasks:
        a = by[t["area"]]
        a[0] += 1
        if t["points"] is None:
            a[2] += 1
        else:
            a[1] += t["points"]
    return by


def pts(v):
    return "" if v is None else f"{v:g}"


def fmt(cell):
    n, p, missing = cell
    if not n:
        return "none"
    s = f"{n} task{'s' if n != 1 else ''} / {p:g} pts"
    return s + (f" ({missing} without pts)" if missing else "")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    key = sys.argv[1].upper()
    version = sys.argv[sys.argv.index("--backlog-version") + 1] if "--backlog-version" in sys.argv else None
    env = load_env()
    story = jira_get(env, f"/rest/api/3/issue/{key}?fields=summary")
    team = team_tasks(env, key)
    b, ai = ai_tasks(key, version)
    old = old_report(key)
    ot = totals(old["tasks"]) if old else {}
    tt, at = totals(team), totals(ai)
    areas = [a for a in ("Backend", "UI", "Frontend", "Mobile", "QA", "Other") if tt.get(a) or at.get(a) or ot.get(a)]
    z = [0, 0, 0]

    L = [f"# {key} · {story['fields']['summary']}",
         f"AI tasks vs team tasks · data generated {date.today():%d %b %Y} · AI task list v{b['version']} ({b['status']})", ""]
    head = "| Area | Team (now) |" + (f" Old AI ({old['date']} report) |" if old else "") + " New AI |"
    L += ["## The numbers", head, "|" + "---|" * (head.count("|") - 1)]
    for a in areas:
        L.append(f"| {a} | {fmt(tt.get(a, z))} |" + (f" {fmt(ot.get(a, z))} |" if old else "") + f" {fmt(at.get(a, z))} |")
    sum_ = lambda d: [sum(v[i] for v in d.values()) for i in range(3)]
    L.append(f"| **Total** | {fmt(sum_(tt))} |" + (f" {fmt(sum_(ot))} |" if old else "") + f" {fmt(sum_(at))} |")
    if old:
        L += ["", f"## Old AI ({old['path']}) vs new AI",
              "Suggested pairs by title words (score 0-1.15); check them by reading.", "",
              "| Old AI task | Pts | Repo | Closest new AI task | Pts | Repo | Score |", "|---|---|---|---|---|---|---|"]
        used = set()
        for o in old["tasks"]:
            sc, m = best_match(o, ai)
            if m and sc >= 0.25:
                used.add(m["n"])
                L.append(f"| AI-{o['n']} {o['title']} | {o['points']} | {o['repo']} | AI-{m['n']} {m['title']} | "
                         f"{m['points']} | {m['repo']} | {sc:.2f} |")
            else:
                L.append(f"| AI-{o['n']} {o['title']} | {o['points']} | {o['repo']} | (no close match) |  |  | {sc:.2f} |")
        for t in ai:
            if t["n"] not in used:
                L.append(f"| (none) |  |  | AI-{t['n']} {t['title']} | {t['points']} | {t['repo']} | new only |")
        orepos = sorted({o["repo"] for o in old["tasks"] if o["repo"]})
        nrepos = sorted({t["repo"] for t in ai if t["repo"]})
        L += ["", f"Repos with tasks: old {', '.join(orepos)}; new {', '.join(nrepos)}."]
    L += ["", "Area is guessed from the title prefix; check rows marked Other.", "",
          "## Team tasks (linked with \"relates to\", ai-generated excluded)",
          "| Area | Key | Type | Title | Pts | Status | Created |", "|---|---|---|---|---|---|---|"]
    for t in sorted(team, key=lambda x: (areas.index(x["area"]) if x["area"] in areas else 9, x["key"])):
        L.append(f"| {t['area']} | {t['key']} | {t['type']} | {t['title'].replace('|', '/')} | "
                 f"{pts(t['points'])} | {t['status']} | {t['created']} |")
    L += ["", "## AI tasks", "| # | Area | Title | Repo | Pts |", "|---|---|---|---|---|"]
    for t in ai:
        L.append(f"| AI-{t['n']} | {t['area']} | {t['title'].replace('|', '/')} | {t['repo']} | {t['points']} |")
    L += ["", "## Task by task (to fill in)", "| Area | Team task | AI task(s) | Match (Same / Partly / Missing in AI / AI only) | Feedback |",
          "|---|---|---|---|---|"]
    for t in team:
        L.append(f"| {t['area']} | {t['key']} {t['title'].replace('|', '/')} |  |  |  |")

    out = ROOT / "reports" / f"{key}-AI-vs-Team-data.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"{out}\nteam: {len(team)} tasks, AI: {len(ai)} tasks")


if __name__ == "__main__":
    main()
