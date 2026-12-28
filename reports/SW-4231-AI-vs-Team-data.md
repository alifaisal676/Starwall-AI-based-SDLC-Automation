# SW-4231 · PT-01: Personal points in recognition posts, with an admin switch and points reporting
AI tasks vs team tasks · data generated 24 Dec 2026 · AI task list v4 (approved)

## The numbers
| Area | Team (now) | Old AI (11 Dec 2026 report) | New AI |
|---|---|---|---|
| Backend | 9 tasks / 16 pts (3 without pts) | 7 tasks / 23 pts | 9 tasks / 30 pts |
| UI | 5 tasks / 6 pts | 2 tasks / 5 pts | 3 tasks / 7 pts |
| Frontend | 24 tasks / 16 pts (13 without pts) | 5 tasks / 12 pts | 2 tasks / 5 pts |
| Mobile | 3 tasks / 6 pts | none | none |
| QA | 1 task / 0 pts (1 without pts) | 1 task / 0 pts | 1 task / 0 pts |
| **Total** | 42 tasks / 44 pts (17 without pts) | 15 tasks / 40 pts | 15 tasks / 42 pts |

## Old AI (SW-4231-AI-vs-Team-Tasks.docx) vs new AI
Suggested pairs by title words (score 0-1.15); check them by reading.

| Old AI task | Pts | Repo | Closest new AI task | Pts | Repo | Score |
|---|---|---|---|---|---|---|
| AI-1 BE: Personal points recognition data model and SQL migration | 3 | SW-backend-core | AI-7 BE: Create spot recognition posts that carry personal points | 5 | sw-feeds | 0.40 |
| AI-2 BE: Admin switch GET and PATCH with who and when audit | 3 | SW-backend-core | AI-2 BE: Admin and internal endpoints to read and update the personal points switch | 3 | SW-backend-core | 0.32 |
| AI-3 BE: Personal points balance endpoint | 1 | SW-backend-core | AI-3 BE: Atomic personal points transfer service and internal transfer endpoint | 5 | SW-backend-core | 0.44 |
| AI-4 BE: Transfer personal points from giver to receivers | 5 | SW-backend-core | AI-3 BE: Atomic personal points transfer service and internal transfer endpoint | 5 | SW-backend-core | 0.53 |
| AI-5 BE: Ledger points type column, personal rows, filter and totals | 3 | SW-backend-core | AI-4 BE: Tag every ledger row with Points type and add the personal points source | 5 | SW-backend-core | 0.48 |
| AI-6 BE: Create spot recognition post with personal points | 5 | sw-feeds | AI-7 BE: Create spot recognition posts that carry personal points | 5 | sw-feeds | 0.71 |
| AI-7 BE: Personal points tiles and official-only analytics filtering | 3 | sw-feeds | AI-8 BE: Exclude personal points posts from existing official analytics aggregates | 2 | sw-feeds | 0.51 |
| AI-8 [UI] Recognize a colleague: personal points option and balance | 3 |  | AI-10 [UI] Build the two new Personal Points Spot Recognition tiles on Points Lifecycle | 2 | sw-admin | 0.32 |
| AI-9 [UI] Recognize a colleague: validation and edge states | 2 |  | (no close match) |  |  | 0.15 |
| AI-10 FE: BackOffice => 3.5 Points Lifecycle dashboard: two new tiles | 2 | sw-admin | AI-13 FE: BackOffice => Points Lifecycle dashboard: two new tiles: Show the new tiles only when enabled or when history exists | 2 | sw-admin | 0.60 |
| AI-11 FE: BackOffice => 3.6 Ledger: clear identification of where points came from | 3 | sw-admin | AI-14 FE: BackOffice => Ledger: clear identification of where points came from: Wire the Points type filter, tags, totals and export column in the ledger | 3 | sw-admin | 0.61 |
| AI-12 FE: BackOffice => 3.1 The admin switch | 3 | sw-admin | AI-2 BE: Admin and internal endpoints to read and update the personal points switch | 3 | SW-backend-core | 0.29 |
| AI-13 Web: 3.2 Giving personal points in a post (switch on) | 3 | starwall-frontend | AI-1 BE: Hand-run SQL for the switch columns and personal points post reference | 2 | SW-backend-core | 0.40 |
| AI-14 Web: 3.4 When the switch is off | 1 | starwall-frontend | (no close match) |  |  | 0.23 |
| AI-15 QA: Test plan for personal points in recognition posts | 0 |  | AI-15 QA: Test plan for personal points in recognition posts | 0 |  | 1.15 |
| (none) |  |  | AI-5 BE: Add the two personal points figures to the points distribution summary | 2 | SW-backend-core | new only |
| (none) |  |  | AI-6 BE: Personal points eligibility endpoint and core client for the recognize form | 3 | sw-feeds | new only |
| (none) |  |  | AI-9 [UI] Build the Personal points in recognition posts switch row in Feed Configurations | 2 | sw-admin | new only |
| (none) |  |  | AI-11 [UI] Build the Points type column, filter and note on the Total Points ledger | 3 | sw-admin | new only |
| (none) |  |  | AI-12 FE: BackOffice => The admin switch: Wire the personal points switch to the core settings endpoints | 3 | sw-admin | new only |

Repos with tasks: old SW-backend-core, starwall-frontend, sw-admin, sw-feeds; new SW-backend-core, sw-admin, sw-feeds.

Area is guessed from the title prefix; check rows marked Other.

## Team tasks (linked with "relates to", ai-generated excluded)
| Area | Key | Type | Title | Pts | Status | Created |
|---|---|---|---|---|---|---|
| Backend | SW-4334 | Task | BE: Organisation switch for personal points in recognition posts with change history | 2 | Done | 2026-12-09 |
| Backend | SW-4335 | Task | BE: Give personal points API with balance check, self-give block and locked transaction | 4 | Done | 2026-12-09 |
| Backend | SW-4336 | Task | BE: Recognition posts with personal points checked and moved before the post is saved | 3 | Done | 2026-12-09 |
| Backend | SW-4337 | Task | BE: Keep personal points recognition posts out of CST content moderation | 2 | Done | 2026-12-09 |
| Backend | SW-4338 | Task | BE: Personal points tiles on Points Lifecycle kept separate from official figures | 2 | Done | 2026-12-09 |
| Backend | SW-4339 | Task | BE: Points type column, tag, filter and export in the Total Points ledger | 3 | Done | 2026-12-09 |
| Backend | SW-4460 | Bug | BE-Automation-Bug: Feed Configurations API – admin without Feed Configuration permission can update settings (200 instead of 403) |  | Done | 2026-12-17 |
| Backend | SW-4461 | Bug | BE-Automation-Bug: Recognition post API – personal points -10 accepted and stored as OFFICIAL -10 |  | Done | 2026-12-17 |
| Backend | SW-4464 | Bug | FE-Automation-Bug: Recognize – Android (Pixel 7) phone width: Next button cannot be tapped, dialog cut off |  | Done | 2026-12-17 |
| UI | SW-4347 | Task | UX/UI: Feed Configurations: Personal Points Distribution card | 1 | Done | 2026-12-09 |
| UI | SW-4348 | Task | UX/UI: Recognition modal: Personal points tab | 1 | Done | 2026-12-09 |
| UI | SW-4349 | Task | UX/UI: Post card: personal points block | 1 | Done | 2026-12-09 |
| UI | SW-4350 | Task | UX/UI: Points Lifecycle tiles, points chips on Spot and Award rows | 2 | Done | 2026-12-09 |
| UI | SW-4351 | Task | UX/UI: Ledger filter dropdown | 1 | Done | 2026-12-09 |
| Frontend | SW-4340 | Task | FE (Web): Personal Points Distribution switch in back office Tool Configurations | 2 | Done | 2026-12-09 |
| Frontend | SW-4341 | Task | FE (Web): Personal points option in the Recognize a Colleague post form | 2 | Done | 2026-12-09 |
| Frontend | SW-4389 | Task | FE => Admin : Connect personal points switch | 2 | Done | 2026-12-09 |
| Frontend | SW-4390 | Task | FE => Admin : Show personal points tiles on dashboard | 1 | Done | 2026-12-09 |
| Frontend | SW-4391 | Task | FE => Admin : Show points type in ledger | 1 | Done | 2026-12-09 |
| Frontend | SW-4392 | Task | FE => Admin : Add points type filter and export | 2 | Done | 2026-12-09 |
| Frontend | SW-4393 | Task | FE => Users : Show personal points option in post form | 1 | Done | 2026-12-09 |
| Frontend | SW-4394 | Task | FE => Users : Validate personal points amount | 1 | Done | 2026-12-09 |
| Frontend | SW-4395 | Task | FE => Users : Send post with personal points | 2 | Done | 2026-12-09 |
| Frontend | SW-4396 | Task | FE => Users : Show personal points on recognition post | 1 | Done | 2026-12-09 |
| Frontend | SW-4397 | Task | FE => Users : Handle switch and balance changes | 1 | Done | 2026-12-09 |
| Frontend | SW-4441 | Task | FE-Auto: Personal Points => Setup (user portal + back office) |  | Done | 2026-12-16 |
| Frontend | SW-4442 | Task | FE-Auto: Personal Points => Admin switch |  | Done | 2026-12-16 |
| Frontend | SW-4443 | Task | FE-Auto: Personal Points => Post form option and validation |  | Done | 2026-12-16 |
| Frontend | SW-4444 | Task | FE-Auto: Personal Points => Send post, post card, balances, notification |  | Done | 2026-12-16 |
| Frontend | SW-4445 | Task | FE-Auto: Personal Points => Switch and balance changes |  | Done | 2026-12-16 |
| Frontend | SW-4446 | Task | FE-Auto: Personal Points => Points Lifecycle tiles and note |  | Done | 2026-12-16 |
| Frontend | SW-4447 | Task | FE-Auto: Personal Points => Ledger points type, filter and export |  | Done | 2026-12-16 |
| Frontend | SW-4448 | Task | FE-Auto: Personal Points => End-to-end flow, smoke, regression, cross-browser |  | Done | 2026-12-16 |
| Frontend | SW-4462 | Bug | FE-Automation-Bug: Recognize – refused personal post stays on preview, points silently removed, Publish still enabled |  | Done | 2026-12-17 |
| Frontend | SW-4463 | Bug | FE-Automation-Bug: Feed Configurations – Save before settings load overwrites them with defaults |  | Done | 2026-12-17 |
| Frontend | SW-4465 | Bug | FE-Automation-Bug: Points wallet – old balance shown after publishing a post (30 s cache) |  | Done | 2026-12-17 |
| Frontend | SW-4466 | Bug | FE-Automation-Bug: Recognize – Select Points: + after moving the slider restarts from the old value |  | Done | 2026-12-17 |
| Frontend | SW-4467 | Bug | FE-Automation-Bug: Feed – recognition card throws TypeError for a post without media |  | Done | 2026-12-17 |
| Mobile | SW-4420 | Task | Mobile: Personal points in Recognize a Colleague form UI | 2 | Done | 2026-12-11 |
| Mobile | SW-4421 | Task | Mobile: Personal points in Recognize a Colleague form API integration | 2 | Done | 2026-12-11 |
| Mobile | SW-4422 | Task | Mobile: Personal points block on post card | 2 | Done | 2026-12-11 |
| QA | SW-4453 | Task | QA: Personal points in recognition posts, admin switch and points reporting (PT-01) |  | Done | 2026-12-17 |

## AI tasks
| # | Area | Title | Repo | Pts |
|---|---|---|---|---|
| AI-1 | Backend | BE: Hand-run SQL for the switch columns and personal points post reference | SW-backend-core | 2 |
| AI-2 | Backend | BE: Admin and internal endpoints to read and update the personal points switch | SW-backend-core | 3 |
| AI-3 | Backend | BE: Atomic personal points transfer service and internal transfer endpoint | SW-backend-core | 5 |
| AI-4 | Backend | BE: Tag every ledger row with Points type and add the personal points source | SW-backend-core | 5 |
| AI-5 | Backend | BE: Add the two personal points figures to the points distribution summary | SW-backend-core | 2 |
| AI-6 | Backend | BE: Personal points eligibility endpoint and core client for the recognize form | sw-feeds | 3 |
| AI-7 | Backend | BE: Create spot recognition posts that carry personal points | sw-feeds | 5 |
| AI-8 | Backend | BE: Exclude personal points posts from existing official analytics aggregates | sw-feeds | 2 |
| AI-9 | UI | [UI] Build the Personal points in recognition posts switch row in Feed Configurations | sw-admin | 2 |
| AI-10 | UI | [UI] Build the two new Personal Points Spot Recognition tiles on Points Lifecycle | sw-admin | 2 |
| AI-11 | UI | [UI] Build the Points type column, filter and note on the Total Points ledger | sw-admin | 3 |
| AI-12 | Backend | FE: BackOffice => The admin switch: Wire the personal points switch to the core settings endpoints | sw-admin | 3 |
| AI-13 | Frontend | FE: BackOffice => Points Lifecycle dashboard: two new tiles: Show the new tiles only when enabled or when history exists | sw-admin | 2 |
| AI-14 | Frontend | FE: BackOffice => Ledger: clear identification of where points came from: Wire the Points type filter, tags, totals and export column in the ledger | sw-admin | 3 |
| AI-15 | QA | QA: Test plan for personal points in recognition posts |  | 0 |

## Task by task (to fill in)
| Area | Team task | AI task(s) | Match (Same / Partly / Missing in AI / AI only) | Feedback |
|---|---|---|---|---|
| Backend | SW-4334 BE: Organisation switch for personal points in recognition posts with change history |  |  |  |
| Backend | SW-4335 BE: Give personal points API with balance check, self-give block and locked transaction |  |  |  |
| Backend | SW-4336 BE: Recognition posts with personal points checked and moved before the post is saved |  |  |  |
| Backend | SW-4337 BE: Keep personal points recognition posts out of CST content moderation |  |  |  |
| Backend | SW-4338 BE: Personal points tiles on Points Lifecycle kept separate from official figures |  |  |  |
| Backend | SW-4339 BE: Points type column, tag, filter and export in the Total Points ledger |  |  |  |
| Frontend | SW-4340 FE (Web): Personal Points Distribution switch in back office Tool Configurations |  |  |  |
| Frontend | SW-4341 FE (Web): Personal points option in the Recognize a Colleague post form |  |  |  |
| UI | SW-4347 UX/UI: Feed Configurations: Personal Points Distribution card |  |  |  |
| UI | SW-4348 UX/UI: Recognition modal: Personal points tab |  |  |  |
| UI | SW-4349 UX/UI: Post card: personal points block |  |  |  |
| UI | SW-4350 UX/UI: Points Lifecycle tiles, points chips on Spot and Award rows |  |  |  |
| UI | SW-4351 UX/UI: Ledger filter dropdown |  |  |  |
| Frontend | SW-4389 FE => Admin : Connect personal points switch |  |  |  |
| Frontend | SW-4390 FE => Admin : Show personal points tiles on dashboard |  |  |  |
| Frontend | SW-4391 FE => Admin : Show points type in ledger |  |  |  |
| Frontend | SW-4392 FE => Admin : Add points type filter and export |  |  |  |
| Frontend | SW-4393 FE => Users : Show personal points option in post form |  |  |  |
| Frontend | SW-4394 FE => Users : Validate personal points amount |  |  |  |
| Frontend | SW-4395 FE => Users : Send post with personal points |  |  |  |
| Frontend | SW-4396 FE => Users : Show personal points on recognition post |  |  |  |
| Frontend | SW-4397 FE => Users : Handle switch and balance changes |  |  |  |
| Mobile | SW-4420 Mobile: Personal points in Recognize a Colleague form UI |  |  |  |
| Mobile | SW-4421 Mobile: Personal points in Recognize a Colleague form API integration |  |  |  |
| Mobile | SW-4422 Mobile: Personal points block on post card |  |  |  |
| Frontend | SW-4441 FE-Auto: Personal Points => Setup (user portal + back office) |  |  |  |
| Frontend | SW-4442 FE-Auto: Personal Points => Admin switch |  |  |  |
| Frontend | SW-4443 FE-Auto: Personal Points => Post form option and validation |  |  |  |
| Frontend | SW-4444 FE-Auto: Personal Points => Send post, post card, balances, notification |  |  |  |
| Frontend | SW-4445 FE-Auto: Personal Points => Switch and balance changes |  |  |  |
| Frontend | SW-4446 FE-Auto: Personal Points => Points Lifecycle tiles and note |  |  |  |
| Frontend | SW-4447 FE-Auto: Personal Points => Ledger points type, filter and export |  |  |  |
| Frontend | SW-4448 FE-Auto: Personal Points => End-to-end flow, smoke, regression, cross-browser |  |  |  |
| QA | SW-4453 QA: Personal points in recognition posts, admin switch and points reporting (PT-01) |  |  |  |
| Backend | SW-4460 BE-Automation-Bug: Feed Configurations API – admin without Feed Configuration permission can update settings (200 instead of 403) |  |  |  |
| Backend | SW-4461 BE-Automation-Bug: Recognition post API – personal points -10 accepted and stored as OFFICIAL -10 |  |  |  |
| Frontend | SW-4462 FE-Automation-Bug: Recognize – refused personal post stays on preview, points silently removed, Publish still enabled |  |  |  |
| Frontend | SW-4463 FE-Automation-Bug: Feed Configurations – Save before settings load overwrites them with defaults |  |  |  |
| Backend | SW-4464 FE-Automation-Bug: Recognize – Android (Pixel 7) phone width: Next button cannot be tapped, dialog cut off |  |  |  |
| Frontend | SW-4465 FE-Automation-Bug: Points wallet – old balance shown after publishing a post (30 s cache) |  |  |  |
| Frontend | SW-4466 FE-Automation-Bug: Recognize – Select Points: + after moving the slider restarts from the old value |  |  |  |
| Frontend | SW-4467 FE-Automation-Bug: Feed – recognition card throws TypeError for a post without media |  |  |  |
