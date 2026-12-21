# Prompt: refresh this repo's CLAUDE.md

How to use: open Claude Code in the root of your repo, on your normal working branch, and paste everything
below the line. Claude will explore the repo, ask you a few questions, and push the new CLAUDE.md to your working branch.


---

You are updating this repository's CLAUDE.md. The current file is out of date. The new file is read by:
- developers' Claude Code sessions,
- Starwall's AI planning pipeline, which uses it to decide **which repo and which exact files** a new user story
  needs to change. Wrong or missing paths here end up as wrong file names in Jira tasks.
- Starwall's AI coding agent (coming soon), which uses it to write code the way this team does.

So accuracy matters more than length. **Every path, command and statement must be checked against the real code.**

## Step 1 – Explore (don't trust the old docs)
1. Read the existing CLAUDE.md, `.claude/CLAUDE.md`, `.ai-review/context.md`, README and any docs folder, but treat
   them as possibly wrong.
2. Explore the actual code: folder structure, package.json / config files, entry points, modules, routes, entities,
   migrations, tests, CI files. Use `git log --since="6 months ago" --name-only` to see which areas are active.
3. Make a list of what is wrong or missing in the old files.

## Step 2 – Ask me (the developer)
Ask me these in one message, and wait for my answers:
1. Which branch do we build features on, and how does code reach production?
2. Which folders or modules are old, unused, or about to be removed?
3. What rules does the team follow that aren't visible in the code (naming, reviews, patterns to avoid)?
4. Which shared helpers or services should always be reused instead of writing new ones?
5. Which other Starwall repos does this one talk to, and how (APIs, queues, shared database)?
6. Anything that often confuses new people or AI tools in this repo?
Add up to 3 questions of your own about things you couldn't figure out from the code.

## Step 3 – Check the commands
Run the install, lint, test and build commands (not deploy, not anything that touches a real database or
external service). Only write commands into CLAUDE.md that actually work, or mark them "not verified: <reason>".

## Step 4 – Write the new CLAUDE.md
Use these sections, in this order. Use real paths everywhere. Keep it under ~25,000 characters (the AI pipeline
reads at most 40,000 characters, and it only reads the root CLAUDE.md, so the feature map must be in this file).

1. **What this repo is**: one short paragraph; stack and main versions.
2. **Branches and release flow**: the working branch, how code reaches staging/production.
3. **Commands**: install, run locally, lint, test (all and one file), build, migrations.
4. **Folder map**: each top-level and important second-level folder, one line each: what lives there.
5. **Feature map** (the most important section): one line per business feature/module
   (e.g. surveys, OKRs, payroll, chat, notifications) → the real paths of its main files
   (module, controller/routes, service, entity/schema, DTOs, frontend pages/components, tests).
6. **How to add common things**: step-by-step recipes with real example paths, for example:
   new API endpoint, new entity + migration, new page/screen, new component, new background job.
7. **Conventions**: naming, validation, error handling, auth/permissions, logging, i18n, state management.
8. **Reuse these**: shared services, utilities and base classes, each with its path and a one-line purpose.
9. **Don't touch / legacy**: deprecated or generated folders, and what to use instead.
10. **Tests**: where they live, how they are written, fixtures/mocks, what a PR must include.
11. **Other repos**: which Starwall repos this one calls or is called by, and through which endpoints/clients.
12. **Gotchas**: known traps (env setup, slow tests, circular imports, special build steps).
13. **Keeping this file current**: copy this section exactly:

    > **Rule for Claude and developers:** whenever a change adds, moves, renames or deletes a module, feature,
    > folder, command, shared helper or convention, update the matching section of this file **in the same commit or PR**.
    > Keep entries to one line where possible. Do not add a change history here (git has it). Update the
    > "Last verified" line below when you check the whole file.
    >
    > Last verified: <date>, commit <short sha>, by <developer name>

Rules:
- **Verify every path exists** (list it or open it) before writing it. No guessed paths.
- **No secrets**: no keys, passwords, tokens, connection strings or real env values. Name env variables only.
- Write short, plain sentences. Bullet lists and tables are better than long text.
- If a detail is better placed close to the code (a big module with its own rules), you may also add a short
  CLAUDE.md inside that folder, but the root file must still list the feature and its paths.

## Step 5 – `.ai-review/context.md`
If this file exists, it is used by the PR review bot and is read **before** CLAUDE.md by the planning pipeline.
Make sure it does not contradict the new CLAUDE.md: fix outdated paths or facts in it, keep its review rules,
and don't copy the whole CLAUDE.md into it.

## Step 6 – Deliver
1. Show me the full new CLAUDE.md (and the changes to context.md, if any) and a short list of what was wrong in
   the old file and what you could not verify. Wait for my OK; fix anything I point out.
2. Make sure you are on the working branch from Step 2 (not `production`/`master`, unless I say that is where we
   work) and that it is up to date: `git pull`.
3. Commit only CLAUDE.md (and `.ai-review/context.md` if changed) with the message
   `docs: refresh CLAUDE.md (verified <date>)`. Don't include any other changed files.
4. Ask me before pushing, then `git push` to the working branch.
5. Confirm the push worked (show the commit id and branch). If it failed, tell me plainly why. Don't pretend it worked.
