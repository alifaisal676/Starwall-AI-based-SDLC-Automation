# Deploy the code finder change (alifaisal_code_finder)

## Latest change (2026-12-24): optional `docs_branch`, for tests only
A request may now say where to read the guidance files (CLAUDE.md, `.ai-review/context.md`) from, separately from
the code: `"docs_branch": "latest"` (today's working branch: WORK_BRANCHES or the default branch) or a branch/commit.
Used by `python tools/test_run.py <KEY> --pin <repo>=<sha> --docs-latest` to compare old runs fairly:
**the same old code, with the old vs the new CLAUDE.md**. Normal M1–M4 runs never send it, so nothing changes
for them. The response then also contains `docs_commit`.
Tested locally against a fake CodeCommit: 9 new checks + the 16 earlier ones, all pass.

Steps: same as below (publish a version first, replace `lambda_function.py`, Deploy). No new environment variables.
CloudWatch shows `Guidance files from <repo>@<branch> (<commit>)` when the option is used.

## Earlier change (2026-12-21, deployed 2026-12-22)
1. Reads **both** `CLAUDE.md` (root, or `.claude/CLAUDE.md`) **and** `.ai-review/context.md`, CLAUDE.md first.
   Together they stay within 40,000 characters (context.md keeps at least 8,000 when CLAUDE.md is very long).
2. Optional environment variable **`WORK_BRANCHES`** (JSON) chooses the branch to read per repo. Set on
   2026-12-24 to staging for sw-admin, sw-cst, sw-store-frontend, starwall-frontend and SW-Performance-API.
   A pinned commit from n8n still wins.

## Steps (AWS console, us-east-2 or wherever the function lives)
1. Lambda → `alifaisal_code_finder` → **Versions → Publish new version** first (so you can roll back).
2. **Code** tab → open `lambda_function.py` → replace all its text with this folder's `lambda_function.py` → **Deploy**.
3. Keep the `WORK_BRANCHES` environment variable as it is.
4. Test: run one story locally, then CloudWatch `/aws/lambda/alifaisal_code_finder` shows lines like
   `Loaded CLAUDE.md (... chars)`.

Roll back: open the version you published in step 1 (Versions → that number → Code), copy its
`lambda_function.py` back into the function and Deploy. The old code is also in `lambda ftns/alifaisal_code_finder.zip`.
