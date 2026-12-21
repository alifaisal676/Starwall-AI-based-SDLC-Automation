# Deploy the code finder change (alifaisal_code_finder)

What changed (2026-12-21):
1. Reads **both** `CLAUDE.md` (root, or `.claude/CLAUDE.md`) **and** `.ai-review/context.md`, CLAUDE.md first.
   Before, it used only the first file it found, so a repo with context.md never had its CLAUDE.md read.
   Together they stay within 40,000 characters (context.md keeps at least 8,000 when CLAUDE.md is very long).
2. New optional environment variable **`WORK_BRANCHES`** (JSON) chooses the branch to read per repo, e.g.
   `{"sw-admin": "staging"}`. Not set = the same default branches as before. A pinned commit from n8n still wins.

Tested locally against a fake CodeCommit (16 checks: every file combination, size limits, branch choice).

## Steps (AWS console, us-east-2 or wherever the function lives)
1. Lambda → `alifaisal_code_finder` → **Versions → Publish new version** first (so you can roll back).
2. **Code** tab → open `lambda_function.py` → replace all its text with this folder's `lambda_function.py` → **Deploy**.
3. Leave `WORK_BRANCHES` unset for now. Add it (Configuration → Environment variables) only when the developers
   confirm their working branches.
4. Test: run one story locally (`python tools/test_run.py SW-4229`), then CloudWatch
   `/aws/lambda/alifaisal_code_finder` should show lines like `Loaded CLAUDE.md (... chars)` and
   `Loaded .ai-review/context.md (... chars)`.

Roll back: open the version you published in step 1 (Versions → that number → Code), copy its
`lambda_function.py` back into the function and Deploy. The old code is also in `lambda ftns/alifaisal_code_finder.zip`.
