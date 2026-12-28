"""
Starwall code finder (M2): which existing files does a Jira requirement touch?

Called by n8n through a Lambda function URL:
  POST {"repo": "Ali-Test-Repo", "branch": "main", "key": "SW-1", "title": "...", "description": "..."}
  ("branch" is optional: a branch name or a full commit id; default = WORK_BRANCHES or the repo's default branch)
  ("docs_branch" is optional, for tests: read CLAUDE.md/context.md from this branch/commit, or "latest")
  header X-Api-Key: <same key as the gateway>

It pins the branch to one commit, then lets the AI search and open files (read-only)
through the gateway's /chat endpoint (task "find_code"), and returns evidence-backed findings.
"""

import base64
import fnmatch
import hmac
import json
import os
import time
import urllib.error
import urllib.request

import boto3
from botocore.exceptions import ClientError

codecommit = None  # set per request, in the region the repo lives in
_codecommit_clients = {}
secrets = boto3.client("secretsmanager")

GATEWAY_URL = os.environ["GATEWAY_URL"].rstrip("/")
GATEWAY_KEY_SECRET = os.environ.get("GATEWAY_KEY_SECRET", "ali.faisal-gateway-api-key")

# Repos the code finder may read: region and default branch (confirmed by Ali, 2026-12-02).
# Keep in sync with REPO_CATALOG in the gateway and with repo-catalog.md.
# The branch actually read can be changed per repo without a code change: set the Lambda
# environment variable WORK_BRANCHES to JSON, e.g. {"sw-admin": "staging"} (the branch the
# developers work on, so the AI sees the newest code and CLAUDE.md).
REPOS = {
    "SW-backend-core":    ("us-east-2", "staging"),
    "sw-feeds":           ("us-east-2", "staging"),
    "SW-Performance-API": ("us-east-2", "master"),
    "sw-store":           ("us-east-2", "staging"),
    "sw-admin":           ("us-east-2", "production"),
    "sw-cst":             ("us-east-2", "production"),
    "sw-store-frontend":  ("us-east-2", "production"),
    "starwall-frontend":  ("us-east-1", "frontend"),
    "starwall-mobile":    ("us-east-1", "production"),
    "Ali-Test-Repo":      ("us-east-2", "main"),       # test only
}

# Agent safety limits
MAX_ROUNDS = 10            # model calls per request
MAX_FILES_READ = 15        # read_file calls per request
MAX_READ_CHARS = 20_000    # per file returned to the model
MAX_LIST_ENTRIES = 200     # per list_files / search_files call
MAX_INDEX_FILES = 5_000    # files indexed for search_files
INDEX_MAX_SEEN = 50_000    # stop listing the tree after this many entries (repos with committed dependencies)
INDEX_TIME_BUDGET = 90     # seconds for the fallback folder walk; the AI then searches what was indexed
MAX_TICKET_CHARS = 20_000
SKIP_FOLDERS = ("node_modules", "dist", "build", "coverage", ".git", ".angular", "vendor")

# Repo notes: the developers' CLAUDE.md (root, or .claude/ if there is no root file) AND the
# PR-review notes in .ai-review/context.md. Both are sent; CLAUDE.md first because it describes
# where the code lives. Together they stay within the gateway's 40,000-character limit.
CLAUDE_MD_PATHS = ("CLAUDE.md", ".claude/CLAUDE.md")  # first one found is used
REVIEW_NOTES_PATH = ".ai-review/context.md"
MAX_REPO_CONTEXT_CHARS = 40_000
MIN_REVIEW_NOTES_CHARS = 8_000  # room kept for context.md when CLAUDE.md is very long

_api_key = None


def load_work_branches():
    raw = os.environ.get("WORK_BRANCHES", "").strip()
    if not raw:
        return {}
    try:
        value = json.loads(raw)
    except ValueError:
        print("WORK_BRANCHES is not valid JSON; using the default branches")
        return {}
    if not isinstance(value, dict):
        print("WORK_BRANCHES must be a JSON object; using the default branches")
        return {}
    unknown = [r for r in value if r not in REPOS]
    if unknown:
        print(f"WORK_BRANCHES: ignoring unknown repos {unknown}")
    return {r: str(b) for r, b in value.items() if r in REPOS and str(b).strip()}


WORK_BRANCHES = load_work_branches()


def lambda_handler(event, context):
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    key = headers.get("x-api-key", "")
    if not key or not hmac.compare_digest(key, get_api_key()):
        return respond(401, {"error": "Invalid or missing API key"})

    try:
        body = event.get("body") or "{}"
        if event.get("isBase64Encoded"):
            body = base64.b64decode(body).decode("utf-8")
        req = json.loads(body)
    except ValueError:
        return respond(400, {"error": "Body must be JSON"})

    repo = str(req.get("repo", ""))
    if repo not in REPOS:
        return respond(400, {"error": f"Repo '{repo}' is not allowed. Known: {list(REPOS)}"})
    title = str(req.get("title", "")).strip()
    description = str(req.get("description") or "").strip()
    if not (title or description):
        return respond(400, {"error": "Ticket has no title or description"})
    if len(title) + len(description) > MAX_TICKET_CHARS:
        return respond(413, {"error": "Ticket is too large"})

    region, default_branch = REPOS[repo]
    use_region(region)
    # A branch or commit in the request wins (n8n pins old commits for tests); otherwise the
    # developers' working branch from WORK_BRANCHES; otherwise the repo's default branch.
    branch = str(req.get("branch") or WORK_BRANCHES.get(repo) or default_branch)
    try:
        # GetFolder returns the commit the branch points to; used instead of GetBranch,
        # which the Lambda role does not have.
        commit = codecommit.get_folder(repositoryName=repo, commitSpecifier=branch, folderPath="/")["commitId"]
    except ClientError as e:
        return respond(400, {"error": f"Could not read branch '{branch}': {e}"})
    print(f"{req.get('key', '')}: '{title}' in {repo}@{branch} ({commit[:8]})")

    # Optional, for tests only: read CLAUDE.md / context.md from another branch or commit than the code
    # (e.g. old pinned code + today's CLAUDE.md). "latest" = WORK_BRANCHES or the default branch.
    docs_branch = str(req.get("docs_branch") or "").strip()
    docs_commit = commit
    if docs_branch:
        if docs_branch == "latest":
            docs_branch = WORK_BRANCHES.get(repo) or default_branch
        try:
            docs_commit = codecommit.get_folder(repositoryName=repo, commitSpecifier=docs_branch,
                                                folderPath="/")["commitId"]
        except ClientError as e:
            return respond(400, {"error": f"Could not read docs branch '{docs_branch}': {e}"})
        print(f"Guidance files from {repo}@{docs_branch} ({docs_commit[:8]})")

    try:
        index = build_index(repo, commit)
        repo_context = get_repo_context(repo, docs_commit)
        result = run_agent(req.get("key", ""), title, description, repo, commit, index, repo_context)
    except Exception as e:
        print(f"Code finder failed: {e}")
        return respond(502, {"error": f"Code finder failed: {e}"})

    extra = {"docs_commit": docs_commit} if docs_commit != commit else {}
    return respond(200, {"repo": repo, "branch": branch, "commit": commit, **extra, **result})


def respond(status, body):
    return {"statusCode": status, "headers": {"Content-Type": "application/json"}, "body": json.dumps(body)}


def use_region(region):
    global codecommit
    if region not in _codecommit_clients:
        _codecommit_clients[region] = boto3.client("codecommit", region_name=region)
    codecommit = _codecommit_clients[region]


# ---------- Reading the repo ----------

def _skipped(path):
    return any(part in SKIP_FOLDERS for part in path.split("/")[:-1])


def build_index(repo, commit):
    """All file paths at the commit (for search_files), skipping dependency and build folders.

    Fast path: GetDifferences without a "before" commit lists the whole tree, about 100 files per
    call (starwall-mobile: ~21 calls instead of 1,190 GetFolder calls, which timed out at 300 s).
    If that call is refused, fall back to walking folders, in parallel and with a time budget."""
    t0 = time.time()
    try:
        paths, seen = [], 0
        for page in codecommit.get_paginator("get_differences").paginate(
                repositoryName=repo, afterCommitSpecifier=commit):
            for d in page.get("differences", []):
                path = (d.get("afterBlob") or {}).get("path")
                seen += 1
                if path and not _skipped(path):
                    paths.append(path)
            if len(paths) >= MAX_INDEX_FILES or seen >= INDEX_MAX_SEEN:
                break
        print(f"Indexed {len(paths)} file(s) in {time.time() - t0:.1f}s (tree listing)")
        return sorted(paths)[:MAX_INDEX_FILES]
    except ClientError as e:
        print(f"Tree listing not available ({e.response.get('Error', {}).get('Code')}); walking folders instead")
    return walk_folders(repo, commit, t0)


def walk_folders(repo, commit, t0):
    """Fallback: GetFolder per folder, breadth-first (top folders first), 8 at a time, within INDEX_TIME_BUDGET."""
    from concurrent.futures import ThreadPoolExecutor
    client = codecommit
    paths, level, partial = [], ["/"], False

    def one(folder):
        return client.get_folder(repositoryName=repo, commitSpecifier=commit, folderPath=folder)

    with ThreadPoolExecutor(max_workers=8) as pool:
        while level and len(paths) < MAX_INDEX_FILES:
            if time.time() - t0 > INDEX_TIME_BUDGET:
                partial = True
                break
            nxt = []
            for resp in pool.map(one, level):
                paths += [f["absolutePath"] for f in resp.get("files", [])]
                nxt += [f["absolutePath"] for f in resp.get("subFolders", [])
                        if f["absolutePath"].split("/")[-1] not in SKIP_FOLDERS]
            level = nxt
    print(f"Indexed {len(paths)} file(s) in {time.time() - t0:.1f}s (folder walk{', PARTIAL: time budget reached' if partial else ''})")
    return sorted(paths)[:MAX_INDEX_FILES]


def read_text(repo, commit, path):
    """A file's text at the commit, or None if it does not exist or cannot be read."""
    try:
        content = codecommit.get_file(repositoryName=repo, commitSpecifier=commit, filePath=path)["fileContent"]
    except codecommit.exceptions.FileDoesNotExistException:
        return None
    except ClientError as e:
        print(f"Could not read {path} ({e})")
        return None
    return content.decode("utf-8", "replace")


def get_repo_context(repo, commit):
    """The team's notes about the repo: CLAUDE.md (root or .claude/) plus .ai-review/context.md,
    each under its own heading. Empty if neither exists."""
    claude_path, claude = next(((p, t) for p in CLAUDE_MD_PATHS
                                if (t := read_text(repo, commit, p)) and t.strip()), (None, ""))
    notes = read_text(repo, commit, REVIEW_NOTES_PATH) or ""
    if not claude.strip() and not notes.strip():
        print(f"No repo notes in {repo}")
        return ""

    parts = []
    room = MAX_REPO_CONTEXT_CHARS
    if claude.strip():
        keep = room - (MIN_REVIEW_NOTES_CHARS if notes.strip() else 0)
        header = f"# From {claude_path} (developers' guide to this repo)\n"
        text = claude[:max(0, keep - len(header))]
        parts.append(header + text)
        room -= len(parts[-1])
        print(f"Loaded {claude_path} ({len(text)} of {len(claude)} chars)")
    if notes.strip() and room > 200:
        header = f"\n\n# From {REVIEW_NOTES_PATH} (PR review notes)\n"
        text = notes[:max(0, room - len(header))]
        parts.append(header + text)
        print(f"Loaded {REVIEW_NOTES_PATH} ({len(text)} of {len(notes)} chars)")
    return "".join(parts)


# ---------- Calling the AI gateway ----------

def get_api_key():
    global _api_key
    if _api_key is None:
        value = secrets.get_secret_value(SecretId=GATEWAY_KEY_SECRET)["SecretString"].strip()
        # The secret may be plaintext or a key/value pair like {"api_key": "..."}
        try:
            parsed = json.loads(value)
        except ValueError:
            parsed = value
        if isinstance(parsed, dict):
            parsed = next(iter(parsed.values()), "")
        _api_key = str(parsed).strip().strip('"')
    return _api_key


RETRY_STATUS = (429, 500, 502, 503, 504)  # temporary errors worth retrying
RETRY_WAITS = (5, 15)                      # seconds to wait before retry 1 and 2


def call_gateway(path, payload):
    data = json.dumps(payload).encode("utf-8")
    for attempt in range(len(RETRY_WAITS) + 1):
        req = urllib.request.Request(
            f"{GATEWAY_URL}{path}",
            data=data,
            headers={"Content-Type": "application/json", "X-Api-Key": get_api_key()},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=240) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:500]
            if e.code in RETRY_STATUS and attempt < len(RETRY_WAITS):
                wait = RETRY_WAITS[attempt]
                print(f"Gateway {path} returned {e.code} ({body[:200]}), retrying in {wait}s")
                time.sleep(wait)
                continue
            raise RuntimeError(f"Gateway returned {e.code}: {body}") from None


# ---------- Agent: the model searches and opens files ----------

def run_agent(key, title, description, repo, commit, index, repo_context):
    """Loop: ask the model, run the tools it asks for, send results back, until submit_findings."""
    top_level = sorted({p.split("/")[0] + ("/" if "/" in p else "") for p in index})
    text = (
        f"<ticket_key>{key}</ticket_key>\n<title>{title}</title>\n"
        f"<description>\n{description}\n</description>\n\n"
        f"Repository {repo} at commit {commit[:12]} has {len(index)} file(s). Top level:\n"
        + "\n".join(top_level[:MAX_LIST_ENTRIES]) + "\n\n"
        "Find the existing files this requirement touches. Use the tools, then call submit_findings."
    )
    messages = [{"role": "user", "text": text}]
    state = {"files_read": 0, "read_paths": set()}
    model, tokens_in, tokens_out, nudged = None, 0, 0, False

    for round_no in range(1, MAX_ROUNDS + 2):  # +1 leaves room for one last "please submit" nudge
        resp = call_gateway("/chat", {"messages": messages, "task": "find_code", "repo_context": repo_context})
        model = resp.get("model")
        tokens_in += resp.get("input_tokens") or 0
        tokens_out += resp.get("output_tokens") or 0
        calls = resp.get("tool_calls") or []
        messages.append({"role": "assistant", "text": resp.get("text", ""), "tool_calls": calls, "raw": resp.get("raw")})
        print(f"Round {round_no}: {[c['name'] + ' ' + json.dumps(c['args'])[:80] for c in calls] or 'no tool call'}")

        submit = next((c for c in calls if c["name"] == "submit_findings"), None)
        if submit:
            print(f"Finished in {round_no} round(s), {state['files_read']} file(s) read, "
                  f"model {model}, tokens in/out: {tokens_in}/{tokens_out}")
            return {**check_findings(submit["args"], state["read_paths"], index),
                    "files_read": sorted(state["read_paths"]), "model": model,
                    "input_tokens": tokens_in, "output_tokens": tokens_out}

        if not calls:
            if nudged:
                raise RuntimeError("model stopped without calling submit_findings")
            nudged = True
            messages.append({"role": "user", "text": "Please call submit_findings now with your final answer."})
            continue
        if round_no >= MAX_ROUNDS:
            break

        results = [{"id": c["id"], "name": c["name"], "content": run_tool(c, repo, commit, index, state)} for c in calls]
        if round_no == MAX_ROUNDS - 1:
            # Put the note inside the tool result: Gemini rejects a tool turn that also carries plain text
            results[-1]["content"] += "\n\nYou have reached the tool limit. Call submit_findings now."
        messages.append({"role": "tool", "results": results})

    raise RuntimeError(f"no submit_findings after {MAX_ROUNDS} rounds")


def check_findings(args, read_paths, index):
    """Keep only evidence-backed files: a file the model never opened is moved to unknowns."""
    files, unknowns = [], [str(u).strip() for u in args.get("unknowns") or [] if str(u).strip()]
    for f in args.get("relevant_files") or []:
        path = clean_path(str(f.get("path", "")))
        if path in read_paths:
            files.append({
                "path": path,
                "role": str(f.get("role", "")),
                "reason": str(f.get("reason", "")).strip(),
                "lines": str(f.get("lines", "")),
                "confidence": "medium" if str(f.get("confidence", "")).lower() == "medium" else "high",
            })
        elif path in index:
            unknowns.append(f"{path} may be relevant but was not opened to confirm.")
        else:
            print(f"Dropped non-existent file from findings: {path}")
    return {"summary": str(args.get("summary", "")).strip(), "relevant_files": files, "unknowns": unknowns}


def run_tool(call, repo, commit, index, state):
    name, args = call["name"], call.get("args") or {}
    try:
        if name == "read_file":
            path = clean_path(args.get("path", ""))
            if path in state["read_paths"]:
                return f"You already read {path} earlier. Use that copy."
            if state["files_read"] >= MAX_FILES_READ:
                return f"File limit reached ({MAX_FILES_READ}). Use what you have and call submit_findings."
            text = tool_read_file(repo, commit, path)
            if text.startswith("<file "):
                state["files_read"] += 1
                state["read_paths"].add(path)
            return text
        if name == "list_files":
            return tool_list_files(repo, commit, args.get("folder", "/"))
        if name == "search_files":
            return tool_search_files(index, args.get("pattern", ""))
        return f"Unknown tool: {name}"
    except Exception as e:
        print(f"Tool {name} failed: {e}")
        return f"Tool error: {e}"


def clean_path(path):
    path = (path or "").strip().lstrip("/")
    if ".." in path.split("/"):
        raise ValueError("paths with '..' are not allowed")
    return path


def tool_read_file(repo, commit, path):
    path = clean_path(path)
    if not path:
        return "Please give a file path."
    try:
        content = codecommit.get_file(repositoryName=repo, commitSpecifier=commit, filePath=path)["fileContent"]
    except codecommit.exceptions.FileDoesNotExistException:
        return f"File not found: {path}"
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        return f"{path} is a binary file."
    if len(text) > MAX_READ_CHARS:
        text = text[:MAX_READ_CHARS] + f"\n... (truncated, file has {len(text)} characters)"
    numbered = "\n".join(f"{i}: {line}" for i, line in enumerate(text.splitlines(), 1))
    return f"<file path=\"{path}\">\n{numbered}\n</file>"


def tool_list_files(repo, commit, folder):
    folder = clean_path(folder) or "/"
    try:
        resp = codecommit.get_folder(repositoryName=repo, commitSpecifier=commit, folderPath=folder)
    except ClientError as e:
        if e.response.get("Error", {}).get("Code", "") == "FolderDoesNotExistException":
            return f"Folder not found: {folder}"
        raise
    entries = [f"{f['absolutePath']}/" for f in resp.get("subFolders", [])]
    entries += [f["absolutePath"] for f in resp.get("files", [])]
    if len(entries) > MAX_LIST_ENTRIES:
        entries = entries[:MAX_LIST_ENTRIES] + [f"... and {len(entries) - MAX_LIST_ENTRIES} more"]
    return "\n".join(entries) or "(empty folder)"


def tool_search_files(index, pattern):
    pattern = str(pattern).strip().lower()
    if not pattern:
        return "Please give a pattern, e.g. *login*."
    if "*" not in pattern and "?" not in pattern:
        pattern = f"*{pattern}*"
    matches = [p for p in index if fnmatch.fnmatch(p.lower(), pattern)]
    if len(matches) > MAX_LIST_ENTRIES:
        matches = matches[:MAX_LIST_ENTRIES] + [f"... and {len(matches) - MAX_LIST_ENTRIES} more"]
    return "\n".join(matches) or f"No files match {pattern}"
