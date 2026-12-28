# Can an AI write our backend code? Real-code test results

**Dates:** 27–28 Dec 2026 · **Repo:** SW-backend-core · **Compared with:** Habib Ahmad's real commits
**AI coder:** OpenCode + DeepSeek v4.1 flash, through our own Cloudflare Worker (no internet, no push, code never left our setup)

---

## In one minute

- ✅ **The AI coder works.** On real Starwall code, it built features that compile, broke no existing tests and changed the same files Habib changed.
- ⚠️ **The weak part is our plan, not the coder.** With Habib's tasks the AI made almost the same choices as Habib. With our pipeline's tasks it made different choices on exactly the points the PO had decided **outside Jira**.
- ⚠️ **The AI doesn't know the existing code well enough.** It adds new endpoints and modules where Habib extended existing ones.
- 💲 **Cost:** about **$5–16 per story**; **time:** 40–80 minutes per story, with no human involved.
- 🔧 **Next:** fix the plan steps (answer questions at the gate, read Jira comments, prefer extending code), then test again.

---

## What we tested

We took the code **as it was just before Habib's commit** and asked the AI to build the same story.
The AI could not see Habib's commit: there was no git history.

We ran it in two ways, to find out where differences come from:

| Run | What the AI got as instructions | What it tells us |
|---|---|---|
| **A** | Tasks made by **our pipeline** (M1 analysis → M3 design → M4 tasks) | How good is the full pipeline? |
| **B** | **Habib's own Jira tasks** | How good is the coder on its own? |

If B is good and A is not, the problem is in the plan. That is what happened.

---

## Results at a glance

| | SW-4228 · A (our tasks) | SW-4228 · B (Habib's tasks) | SW-4231 · B (Habib's tasks) |
|---|---|---|---|
| Code compiles | ✅ | ✅ | ✅ |
| Existing tests still pass | ✅ | ✅ | ✅ |
| Changed the same files as Habib | 7 of 9 | **9 of 9** | 9 of 21 (all the main ones) |
| Made the same design choices as Habib | ❌ 3 big differences | ✅ almost all | 🟡 mostly; more new code than needed |
| Amount of code vs Habib | ~6× | ~2× | ~2.5× |
| Time | 38 min | 49 min | ~80 min |
| Cost | ~$5 | ~$7 | ~$16 |

*Habib's commits: SW-4228 = 9 files / 269 lines, SW-4231 = 21 files / 1,449 lines. Most of the AI's extra lines are tests.*

---

## Why the results differ (3 reasons)

### 1. Decisions made outside Jira never reached the AI (the biggest reason)
Habib's tasks contain rules "decided with PO on 10 Dec". These rules are **not in the story**.
Our M1 analysis **did ask** about them, but in testing nobody answered, so M3 had to guess and guessed wrong:

| Question | PO's decision (in Habib's tasks) | Our pipeline's guess |
|---|---|---|
| Where does the super index go? | First in the list | Last in the list |
| How do we mark it? | No extra field | A new `isSuper` flag |
| What happens to old surveys? | Leave them unchanged | Change them too |

### 2. The AI adds new things where Habib extended existing ones
| Feature (SW-4231) | Habib | AI |
|---|---|---|
| Recognition on/off switch | Extended the **existing** feed-settings endpoint | Added **3 new** endpoints |
| Give personal points | Added to the **existing** users module, plus a rollback endpoint | Built a **new** module |
| Export with points type | Extended the **existing** filter | Added a **new** export endpoint |

The cause: our code finder reads at most 15 files, so the design said the existing endpoint "was not in the findings".

### 3. Big or vague tasks make the AI loop
One task ran for 35 minutes and made 343 AI calls while fixing its own tests over and over. That is also where most of the cost comes from.

---

## What we'll fix next

| # | Fix | Solves |
|---|---|---|
| 1 | The M1 approval page **requires an answer** to every open question before it can be approved, and the answers go into the design | Reason 1 |
| 2 | Read **Jira comments** and linked notes, not only the story text | Reason 1 |
| 3 | Design rule: **extend existing endpoints and modules**; add a new endpoint only when the story needs one | Reason 2 |
| 4 | The code finder looks specifically for **existing endpoints, settings and DTOs** for the feature | Reason 2 |
| 5 | The coder: a **limit per task**, the **file list** given up front, and **cheaper repeat calls** (caching) | Reason 3 and cost |

**Fix 1 status (28 Dec): built and tested on SW-4228.** Approval is refused until every question is answered
or ticked "the AI may decide". With the PO's answers, the new design now lists the super index **first** (and as the default)
and leaves **old surveys unchanged**. On "no separate flag" it did not follow the answer: it kept the flag and raised the
conflict with the acceptance criteria and Figma as an open question for the architect.

---

## Still open
- **Habib's review:** ask Habib to score the AI's code from 1 to 5 (diffs are kept locally, not in git).
- **SW-4231 with our own tasks** wasn't run. Prediction: it would miss the CST moderation part and the history table.
- **Mobile code finder** fails on `starwall-mobile` (waiting for the CloudWatch logs).

---

<details>
<summary>Technical details (for engineers)</summary>

- Runner: `m5/eval/run_real.py`. Each task runs in a fresh OpenCode session; all tasks share one workspace; the workspace is committed after each task.
- Base / developer commits: SW-4228 `2938a6e4` → `935d99a0`; SW-4231 `ae73f748` → `c77b4150`.
- Checks: `tsc -p tsconfig.build.json --noEmit` and the full jest suite. The baseline already has 58 failing tests ("should be defined" DI tests); none were added. The awards.controller suite is flaky.
- Tokens in/out: A-4228 16.1M / 0.21M · B-4228 23.4M / 0.20M · B-4231 51.9M / 0.44M. Price $0.30 / $1.20 per M tokens (cached input $0.006 per M, not yet confirmed active).
- Timeouts: B-4228 1 of 2 tasks (25 min), B-4231 1 of 5 tasks (35 min); the code was kept and only the agent's log was lost.
- SW-4231 B detail: the moderation exclusion (SW-4337) and the lifecycle tiles (SW-4338) match Habib. Habib also used deadlock-safe lock ordering; the AI used a single row lock.
- Detailed reports: `M5-real-code-SW-4228-2026-12-27.md`, `M5-plan-check-SW-4228-SW-4231-2026-12-27.md`.
</details>
