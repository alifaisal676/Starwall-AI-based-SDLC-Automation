# SW-4229 · SV-03: AI survey assistant that explains results, builds graphs and compares teams
AI tasks vs team tasks · data generated 24 Dec 2026 · AI task list v3 (approved)

## The numbers
| Area | Team (now) | Old AI (11 Dec 2026 report) | New AI |
|---|---|---|---|
| Backend | 6 tasks / 16 pts | 6 tasks / 19 pts | 5 tasks / 16 pts |
| UI | none | 4 tasks / 11 pts | 5 tasks / 11 pts |
| Frontend | 9 tasks / 24 pts | 7 tasks / 18 pts | 6 tasks / 10 pts |
| QA | 1 task / 0 pts (1 without pts) | 1 task / 0 pts | 1 task / 0 pts |
| **Total** | 16 tasks / 40 pts (1 without pts) | 18 tasks / 48 pts | 17 tasks / 37 pts |

## Old AI (SW-4229-AI-vs-Team-Tasks.docx) vs new AI
Suggested pairs by title words (score 0-1.15); check them by reading.

| Old AI task | Pts | Repo | Closest new AI task | Pts | Repo | Score |
|---|---|---|---|---|---|---|
| AI-1 BE: Provider-agnostic AI client behind env config with health check | 3 | SW-backend-core | (no close match) |  |  | 0.15 |
| AI-2 BE: survey_ai_usage table, SQL migration and daily quota service | 2 | SW-backend-core | AI-1 BE: Expose resolved scope and group respondent counts from the survey dashboard service | 1 | SW-backend-core | 0.28 |
| AI-3 BE: Scoped read-only tools service over the survey dashboard data | 3 | SW-backend-core | AI-1 BE: Expose resolved scope and group respondent counts from the survey dashboard service | 1 | SW-backend-core | 0.35 |
| AI-4 BE: SurveyAiService with prompt builder, output validator and template fallback | 5 | SW-backend-core | AI-4 BE: Add POST ai/ask endpoint with prompt, dispatcher, numeric validation and fallback | 5 | SW-backend-core | 0.32 |
| AI-5 BE: SurveyAiScopeGuard for tenant, department and quota enforcement | 3 | SW-backend-core | (no close match) |  |  | 0.15 |
| AI-6 BE: AI DTOs, three endpoints and module registration | 3 | SW-backend-core | (no close match) |  |  | 0.15 |
| AI-7 [UI] Ask AI panel shell with welcome state, suggested prompts and input bar | 3 | sw-admin | AI-5 [UI] Build Ask AI panel entry, welcome message and suggested prompt chips | 2 | sw-admin | 0.44 |
| AI-8 [UI] Answer message layout, Explain these results button and AI label | 2 | sw-admin | AI-6 [UI] Build answer message layout with result, meaning, source and AI label | 2 | sw-admin | 0.48 |
| AI-9 [UI] Chart component with title, scope, period, labelled axes and Download button | 3 | sw-admin | AI-7 [UI] Build inline chart renderer with title, scope, period and labelled axes | 3 | sw-admin | 0.65 |
| AI-10 [UI] Comparison answer layouts: index cards, gap by demographics, department comparison | 3 | sw-admin | (no close match) |  |  | 0.22 |
| AI-11 FE: BackOffice => Where it lives | 3 | sw-admin | AI-10 FE: BackOffice => Where it lives: Host the Ask AI panel on the survey results screen and sync it to the active scope | 2 | sw-admin | 0.35 |
| AI-12 FE: BackOffice => Asking questions | 3 | sw-admin | (no close match) |  |  | 0.20 |
| AI-13 FE: BackOffice => Explanations | 2 | sw-admin | AI-12 FE: BackOffice => Explanations: Wire Explain these results to explain mode and show the summary | 1 | sw-admin | 0.28 |
| AI-14 FE: BackOffice => Graphs | 3 | sw-admin | AI-13 FE: BackOffice => Graphs: Render charts from the answer chartSpec and re-render on change instructions | 2 | sw-admin | 0.29 |
| AI-15 FE: BackOffice => Downloading graphs | 2 | sw-admin | AI-14 FE: BackOffice => Downloading graphs: Download the displayed chart as PNG plus a CSV of the same numbers | 1 | sw-admin | 0.35 |
| AI-16 FE: BackOffice => Comparisons | 2 | sw-admin | AI-15 FE: BackOffice => Comparisons: Show comparison answers as table or chart with the biggest gap explained | 2 | sw-admin | 0.26 |
| AI-17 FE: BackOffice => When it cannot answer | 3 | sw-admin | AI-16 FE: BackOffice => When it cannot answer: Handle unavailable, rate-limit, no-results and clarify responses without breaking the dashboard | 2 | sw-admin | 0.38 |
| AI-18 QA: Test plan for AI survey assistant | 0 |  | AI-17 QA: Test plan for AI survey assistant (SV-03) | 0 |  | 1.15 |
| (none) |  |  | AI-2 BE: Add survey AI guard with allowed scope, small-group suppression and refusals | 3 | SW-backend-core | new only |
| (none) |  |  | AI-3 BE: Build deterministic evidence model from dashboard results for the AI answer | 5 | SW-backend-core | new only |
| (none) |  |  | AI-8 [UI] Build refusal states for off-topic, outside data, individual, small group and scope | 2 | sw-admin | new only |
| (none) |  |  | AI-9 [UI] Build no-results, clarify, unavailable and loading states with Retry | 2 | sw-admin | new only |
| (none) |  |  | AI-11 FE: BackOffice => Asking questions: Wire question input, prompt chips and the ask API call in the panel | 2 | sw-admin | new only |

Repos with tasks: old SW-backend-core, sw-admin; new SW-backend-core, sw-admin.

Area is guessed from the title prefix; check rows marked Other.

## Team tasks (linked with "relates to", ai-generated excluded)
| Area | Key | Type | Title | Pts | Status | Created |
|---|---|---|---|---|---|---|
| Backend | SW-4324 | Task | BE: Build the cached survey results summary sent to the AI for a scope | 4 | Done | 2026-12-09 |
| Backend | SW-4325 | Task | BE: Ask AI endpoint sending rules, summary and question to Claude for text and chart answers | 3 | Done | 2026-12-09 |
| Backend | SW-4326 | Task | BE: Chat context and safeguards for Ask AI: recent history, length cap, timeout, off-topic | 3 | Done | 2026-12-09 |
| Backend | SW-4327 | Task | BE: Validate AI answers so every number matches the survey summary sent | 2 | Done | 2026-12-09 |
| Backend | SW-4328 | Task | BE: Explain these results endpoint giving a plain summary of the selected scope | 2 | Done | 2026-12-09 |
| Backend | SW-4329 | Task | BE: Daily limit on AI survey questions per user with a clear limit message | 2 | Done | 2026-12-09 |
| Frontend | SW-4398 | Task | FE => Admin : Open Ask AI panel for selected scope | 3 | Done | 2026-12-09 |
| Frontend | SW-4399 | Task | FE => Admin : Explain current results | 2 | Done | 2026-12-09 |
| Frontend | SW-4400 | Task | FE => Admin : Ask questions and show answers | 6 | Done | 2026-12-09 |
| Frontend | SW-4401 | Task | FE => Admin : Show AI graphs in panel | 4 | Done | 2026-12-09 |
| Frontend | SW-4402 | Task | FE => Admin : Refine graph by request | 2 | Done | 2026-12-09 |
| Frontend | SW-4403 | Task | FE => Admin : Download AI graph | 2 | Done | 2026-12-09 |
| Frontend | SW-4404 | Task | FE => Admin : Show team and demographic comparisons | 2 | Done | 2026-12-09 |
| Frontend | SW-4405 | Task | FE => Admin : Sync AI panel with scope change | 2 | Done | 2026-12-09 |
| Frontend | SW-4406 | Task | FE => Admin : Handle empty states and errors | 1 | Done | 2026-12-09 |
| QA | SW-4451 | Task | QA: AI survey assistant - explain results, graphs and comparisons (SV-03) |  | Done | 2026-12-17 |

## AI tasks
| # | Area | Title | Repo | Pts |
|---|---|---|---|---|
| AI-1 | Backend | BE: Expose resolved scope and group respondent counts from the survey dashboard service | SW-backend-core | 1 |
| AI-2 | Backend | BE: Add survey AI guard with allowed scope, small-group suppression and refusals | SW-backend-core | 3 |
| AI-3 | Backend | BE: Build deterministic evidence model from dashboard results for the AI answer | SW-backend-core | 5 |
| AI-4 | Backend | BE: Add POST ai/ask endpoint with prompt, dispatcher, numeric validation and fallback | SW-backend-core | 5 |
| AI-5 | UI | [UI] Build Ask AI panel entry, welcome message and suggested prompt chips | sw-admin | 2 |
| AI-6 | UI | [UI] Build answer message layout with result, meaning, source and AI label | sw-admin | 2 |
| AI-7 | UI | [UI] Build inline chart renderer with title, scope, period and labelled axes | sw-admin | 3 |
| AI-8 | UI | [UI] Build refusal states for off-topic, outside data, individual, small group and scope | sw-admin | 2 |
| AI-9 | UI | [UI] Build no-results, clarify, unavailable and loading states with Retry | sw-admin | 2 |
| AI-10 | Frontend | FE: BackOffice => Where it lives: Host the Ask AI panel on the survey results screen and sync it to the active scope | sw-admin | 2 |
| AI-11 | Backend | FE: BackOffice => Asking questions: Wire question input, prompt chips and the ask API call in the panel | sw-admin | 2 |
| AI-12 | Frontend | FE: BackOffice => Explanations: Wire Explain these results to explain mode and show the summary | sw-admin | 1 |
| AI-13 | Frontend | FE: BackOffice => Graphs: Render charts from the answer chartSpec and re-render on change instructions | sw-admin | 2 |
| AI-14 | Frontend | FE: BackOffice => Downloading graphs: Download the displayed chart as PNG plus a CSV of the same numbers | sw-admin | 1 |
| AI-15 | Frontend | FE: BackOffice => Comparisons: Show comparison answers as table or chart with the biggest gap explained | sw-admin | 2 |
| AI-16 | Frontend | FE: BackOffice => When it cannot answer: Handle unavailable, rate-limit, no-results and clarify responses without breaking the dashboard | sw-admin | 2 |
| AI-17 | QA | QA: Test plan for AI survey assistant (SV-03) |  | 0 |

## Task by task (to fill in)
| Area | Team task | AI task(s) | Match (Same / Partly / Missing in AI / AI only) | Feedback |
|---|---|---|---|---|
| Backend | SW-4324 BE: Build the cached survey results summary sent to the AI for a scope |  |  |  |
| Backend | SW-4325 BE: Ask AI endpoint sending rules, summary and question to Claude for text and chart answers |  |  |  |
| Backend | SW-4326 BE: Chat context and safeguards for Ask AI: recent history, length cap, timeout, off-topic |  |  |  |
| Backend | SW-4327 BE: Validate AI answers so every number matches the survey summary sent |  |  |  |
| Backend | SW-4328 BE: Explain these results endpoint giving a plain summary of the selected scope |  |  |  |
| Backend | SW-4329 BE: Daily limit on AI survey questions per user with a clear limit message |  |  |  |
| Frontend | SW-4398 FE => Admin : Open Ask AI panel for selected scope |  |  |  |
| Frontend | SW-4399 FE => Admin : Explain current results |  |  |  |
| Frontend | SW-4400 FE => Admin : Ask questions and show answers |  |  |  |
| Frontend | SW-4401 FE => Admin : Show AI graphs in panel |  |  |  |
| Frontend | SW-4402 FE => Admin : Refine graph by request |  |  |  |
| Frontend | SW-4403 FE => Admin : Download AI graph |  |  |  |
| Frontend | SW-4404 FE => Admin : Show team and demographic comparisons |  |  |  |
| Frontend | SW-4405 FE => Admin : Sync AI panel with scope change |  |  |  |
| Frontend | SW-4406 FE => Admin : Handle empty states and errors |  |  |  |
| QA | SW-4451 QA: AI survey assistant - explain results, graphs and comparisons (SV-03) |  |  |  |
