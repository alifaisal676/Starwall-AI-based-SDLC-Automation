# SW-4229 · SV-03 AI survey assistant: how much of the team's work did the AI cover?

AI task list: live gateway with the new descriptive titles, 19 Dec 2026 (20 tasks, 49 pts), based on the
11 Dec code. Team: the 16 tasks linked to the story with "relates to".

**Why coverage and not task count:** the team splits stories into smaller tasks during refinement, so
"16 team tasks vs 20 AI tasks" says little. This report asks instead: *is every piece of the team's work
in the AI's plan, and how much extra did the AI plan?*

## In short
- **Every team task is covered by the AI's plan**: 14 of 16 fully and 2 partly. No team task is missing.
- That is **35 of the team's 40 points fully covered (88%)** and the remaining 5 points partly.
- The AI planned **extra work worth about 13 points** that the team does not have as tasks:
  - 4 UI design tasks (10 pts): the team linked no UI tasks to this story.
  - A new AI client (3 pts): the team reused the existing model dispatcher.
- Frontend matches one to one. The backend is split differently: the team has one task per feature, while the
  AI has one per endpoint, with the daily limit and number checks inside its main "ask" task.

## Coverage
| Area | Team tasks | Fully covered | Partly covered | Missing | Team pts fully covered |
|---|---|---|---|---|---|
| Backend | 6 (16 pts) | 5 | 1 | 0 | 13 of 16 |
| Frontend | 9 (24 pts) | 8 | 1 | 0 | 22 of 24 |
| QA | 1 (no pts) | 1 | 0 | 0 | – |
| **Total** | **16 (40 pts)** | **14** | **2** | **0** | **35 of 40 (88%)** |

## Points per area
| Area | Team | AI | Comment |
|---|---|---|---|
| Backend | 16 pts | 23 pts | AI adds a new AI client (3) and splits charts, comparisons and the "capabilities" call into their own tasks. |
| UI | 0 pts | 10 pts | The team has no UI tasks linked to this story. |
| Frontend | 24 pts | 16 pts | Same 7 parts. The AI estimates lower (team: 6 pts for "ask and show answers", AI: 3). |
| QA | no pts | 0 pts | One test plan on both sides. |
| **Total** | **40 pts** | **49 pts** | Most of the difference is the UI tasks and the new AI client. |

## Team task by team task
| Area | Team task | Covered by AI task(s) | Coverage | Note |
|---|---|---|---|---|
| Backend | SW-4324 Cached survey results summary sent to the AI (4) | AI-2 | Full | Same summary with small groups removed; the AI does not mention caching. |
| Backend | SW-4325 Ask AI endpoint with text and chart answers (3) | AI-3, AI-6, AI-1 | Full | AI builds a new AI client (AI-1) instead of using the existing dispatcher. |
| Backend | SW-4326 Chat context and safeguards: history, length cap, timeout, off-topic (3) | AI-4, AI-1, AI-14 | **Partly** | Off-topic answers and the timeout are covered. "Last 10 questions as context" and the question length cap are not explicit. |
| Backend | SW-4327 Every number in the answer matches the summary (2) | AI-3 | Full | Inside the AI's ask task. |
| Backend | SW-4328 Explain these results endpoint (2) | AI-5 | Full | |
| Backend | SW-4329 Daily limit on AI questions per user (2) | AI-3, AI-8, AI-19 | Full | Limit in AI-3, remaining count in AI-8, limit message in AI-19. |
| Frontend | SW-4398 Open Ask AI panel for selected scope (3) | AI-13 | Full | |
| Frontend | SW-4399 Explain current results (2) | AI-15 | Full | |
| Frontend | SW-4400 Ask questions and show answers (6) | AI-14 | Full | AI estimates 3 pts. |
| Frontend | SW-4401 Show AI graphs in panel (4) | AI-16 | Full | |
| Frontend | SW-4402 Refine graph by request (2) | AI-16 | Full | AI keeps "change the graph in words" in the same task as showing graphs. |
| Frontend | SW-4403 Download AI graph (2) | AI-17 | Full | |
| Frontend | SW-4404 Show team and demographic comparisons (2) | AI-18 | Full | |
| Frontend | SW-4405 Sync AI panel with scope change (2) | AI-13 | **Partly** | AI-13 loads the scope when the panel opens, but does not say the panel must follow a scope change. |
| Frontend | SW-4406 Handle empty states and errors (1) | AI-19 | Full | |
| QA | SW-4451 Test plan (explain results, graphs, comparisons) | AI-20 | Full | |

## AI tasks the team does not have
| AI task | Pts | Why it is extra |
|---|---|---|
| AI-9 [UI] Ask AI panel shell | 3 | No UI tasks are linked to the story (the 11 Dec report said Zulkifal added 4 UI tasks; they are not linked now). |
| AI-10 [UI] Answer thread layout | 3 | Same as above. |
| AI-11 [UI] Chart card | 2 | Same as above. |
| AI-12 [UI] Loading, empty and error states | 2 | Same as above. |
| AI-1 BE: New AI provider client | 3 | Probably not needed: the code already has a model dispatcher that the AI did not find. Known issue, also in the 11 Dec report. |

## What this tells us
1. **Scope is right.** The AI misses none of the team's work. The gaps are small details (chat history, following a scope change).
2. **Frontend is aligned** with the team's breakdown. Since the title fix, the titles also say what each task does.
3. **Backend overplans slightly**: about 1 extra task, mainly because the code search doesn't find the existing model dispatcher.
4. **UI**: please confirm whether UI tasks exist for this story. If they do, linking them makes the comparison fair.
