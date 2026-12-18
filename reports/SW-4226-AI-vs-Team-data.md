# SW-4226 · PM-01: Full hierarchy view of reportees and OKRs for managers
AI tasks vs team tasks · data generated 18 Dec 2026 · AI task list v1 (approved)

## The numbers
| Area | Team (now) | Old AI (11 Dec 2026 report) | New AI |
|---|---|---|---|
| Backend | 6 tasks / 12 pts | 6 tasks / 17 pts | 7 tasks / 20 pts |
| UI | 5 tasks / 15 pts | 7 tasks / 17 pts | 9 tasks / 20 pts |
| Frontend | 9 tasks / 12 pts (1 without pts) | 6 tasks / 15 pts | 7 tasks / 17 pts |
| Mobile | 4 tasks / 13 pts | none | none |
| QA | 1 task / 0 pts (1 without pts) | 1 task / 0 pts | 1 task / 0 pts |
| **Total** | 25 tasks / 52 pts (2 without pts) | 20 tasks / 49 pts | 24 tasks / 57 pts |

## Old AI (SW-4226-AI-vs-Team-Tasks.docx) vs new AI
Suggested pairs by title words (score 0-1.15); check them by reading.

| Old AI task | Pts | Repo | Closest new AI task | Pts | Repo | Score |
|---|---|---|---|---|---|---|
| AI-1 BE: Period, objective and key result collections plus seed data | 3 | SW-Performance-API | AI-3 BE: Add period, objective and key result schemas and GET /v1/periods | 3 | SW-Performance-API | 0.51 |
| AI-2 BE: Resolve caller scope from the reporting line and deny outsiders | 3 | SW-Performance-API | AI-1 BE: Extend reporting-line endpoint with scope, level tags and lazy branch loading | 3 | SW-backend-core | 0.38 |
| AI-3 BE: Aggregation helpers: counts, progress, status buckets, depth | 3 | SW-Performance-API | AI-4 BE: Team summary aggregation and GET /v1/team/summary | 3 | SW-Performance-API | 0.25 |
| AI-4 BE: Periods and team summary endpoints with scope recalculation | 3 | SW-Performance-API | AI-4 BE: Team summary aggregation and GET /v1/team/summary | 3 | SW-Performance-API | 0.44 |
| AI-5 BE: Team members endpoint with one-level and flattened loading | 3 | SW-Performance-API | AI-5 BE: Team members rows endpoint with lazy per-branch loading | 3 | SW-Performance-API | 0.45 |
| AI-6 BE: Person OKRs endpoint with EDIT / VIEW_ONLY access level | 2 | SW-Performance-API | AI-16 [UI] Build View only banner on the person OKR page | 1 | starwall-frontend | 0.30 |
| AI-7 [UI] My Team page shell, summary panel and no-team empty state | 3 | starwall-frontend | AI-15 [UI] Build My Team empty state | 1 | starwall-frontend | 0.58 |
| AI-8 [UI] Team overview list rows, level tags and text edge states | 3 | starwall-frontend | AI-9 [UI] Build Team overview expandable list rows | 3 | starwall-frontend | 0.51 |
| AI-9 [UI] List expand and collapse states, buttons and branch loading skeletons | 2 | starwall-frontend | AI-10 [UI] Build list states: branch loading skeletons, long text and no objectives | 2 | starwall-frontend | 0.57 |
| AI-10 [UI] Team hierarchy tree cards, connectors, badge and legend | 3 | starwall-frontend | AI-11 [UI] Build Team hierarchy tree canvas with controls, legend and hint line | 3 | starwall-frontend | 0.48 |
| AI-11 [UI] Tree controls: collapse, zoom with percentage and drag to pan | 2 | starwall-frontend | AI-11 [UI] Build Team hierarchy tree canvas with controls, legend and hint line | 3 | starwall-frontend | 0.29 |
| AI-12 [UI] Person OKRs page: objectives, key results and progress | 3 | starwall-frontend | AI-13 [UI] Build Person OKRs page: objectives and key results | 3 | starwall-frontend | 0.86 |
| AI-13 [UI] View-only banner on indirect report OKRs | 1 | starwall-frontend | AI-16 [UI] Build View only banner on the person OKR page | 1 | starwall-frontend | 0.48 |
| AI-14 Web: 3.2 Summary panel (My Team) | 3 | starwall-frontend | AI-18 Web: Summary panel (My Team) | 2 | starwall-frontend | 1.15 |
| AI-15 Web: 3.3 Team overview: expandable list | 3 | starwall-frontend | AI-19 Web: Team overview: expandable list | 3 | starwall-frontend | 1.15 |
| AI-16 Web: 3.4 Team hierarchy: tree view | 3 | starwall-frontend | AI-20 Web: Team hierarchy: tree view | 3 | starwall-frontend | 1.15 |
| AI-17 Web: 3.5 Switching views and period | 2 | starwall-frontend | AI-21 Web: Switching views and period | 2 | starwall-frontend | 1.15 |
| AI-18 Web: 3.6 Opening a person's OKRs | 2 | starwall-frontend | AI-22 Web: Opening a person's OKRs | 2 | starwall-frontend | 1.15 |
| AI-19 Web: 3.7 Empty and edge states | 2 | starwall-frontend | AI-23 Web: Empty and edge states | 2 | starwall-frontend | 1.15 |
| AI-20 QA: Test plan for full team hierarchy view | 0 |  | AI-24 QA: Test plan for full hierarchy team view | 0 |  | 1.15 |
| (none) |  |  | AI-2 BE: Widen reporting line to whole department (head) and organisation (CEO) | 3 | SW-backend-core | new only |
| (none) |  |  | AI-6 BE: Team tree endpoint with direct, indirect and team avg figures | 2 | SW-Performance-API | new only |
| (none) |  |  | AI-7 BE: Person OKR read endpoint with canEdit for indirect reports | 3 | SW-Performance-API | new only |
| (none) |  |  | AI-8 [UI] Build My Team summary panel: scope switch, tiles, status tiles and gauge | 3 | starwall-frontend | new only |
| (none) |  |  | AI-12 [UI] Build tree branch expansion with team-size badge and no-objectives card | 2 | starwall-frontend | new only |
| (none) |  |  | AI-14 [UI] Build Person OKRs page Progress Summary tab | 2 | starwall-frontend | new only |
| (none) |  |  | AI-17 Web: Who can see whom | 3 | starwall-frontend | new only |

Repos with tasks: old SW-Performance-API, starwall-frontend; new SW-Performance-API, SW-backend-core, starwall-frontend.

Area is guessed from the title prefix; check rows marked Other.

## Team tasks (linked with "relates to", ai-generated excluded)
| Area | Key | Type | Title | Pts | Status | Created |
|---|---|---|---|---|---|---|
| Backend | SW-4314 | Task | BE: Reporting-line lookup returning all active employees below a manager | 2 | Done | 2026-12-09 |
| Backend | SW-4315 | Task | BE: Team hierarchy API returning a manager's team tree with Direct and All levels modes | 3 | Done | 2026-12-09 |
| Backend | SW-4316 | Task | BE: Team summary boxes API with figures recalculated for Direct or All levels | 2 | Done | 2026-12-09 |
| Backend | SW-4317 | Task | BE: Team overview list API with each team member's OKR progress for the cycle | 2 | Done | 2026-12-09 |
| Backend | SW-4318 | Task | BE: Reporting-line access check on team, summary and person OKR APIs | 2 | Done | 2026-12-09 |
| Backend | SW-4319 | Task | BE: Read-only OKR and progress summary of a team member for their manager | 1 | Done | 2026-12-09 |
| UI | SW-4237 | Task | [UI] Team Hierarchy: page shell and My Team summary panel | 4 | Done | 2026-12-07 |
| UI | SW-4238 | Task | [UI] Team overview: expandable team list | 4 | Done | 2026-12-07 |
| UI | SW-4239 | Task | [UI] Team hierarchy: tree view | 3 | Done | 2026-12-07 |
| UI | SW-4240 | Task | [UI] Team member OKRs and Progress Summary screens | 2 | Done | 2026-12-07 |
| UI | SW-4241 | Task | [UI] Team Hierarchy: empty and edge states | 2 | Done | 2026-12-07 |
| Frontend | SW-4363 | Task | FE => User Side : Show live data in My Team summary | 2 | Done | 2026-12-09 |
| Frontend | SW-4364 | Task | FE => User Side : Team overview: expandable list | 2 | Done | 2026-12-09 |
| Frontend | SW-4365 | Task | FE=> User Side : Load next level on expand | 2 | Done | 2026-12-09 |
| Frontend | SW-4366 | Task | FE=> User Side : Load team hierarchy tree | 1 | Done | 2026-12-09 |
| Frontend | SW-4367 | Task | FE=> Users Side : Connect period selector and refresh | 2 | Done | 2026-12-09 |
| Frontend | SW-4368 | Task | FE => Users Side : Load member OKR details | 1 | Done | 2026-12-09 |
| Frontend | SW-4369 | Task | FE=> User Side : Make OKRs view-only for indirect reports |  | In Progress | 2026-12-09 |
| Frontend | SW-4370 | Task | FE => User Side : Handle empty states and errors | 1 | Done | 2026-12-09 |
| Frontend | SW-4371 | Task | FE => User Side : Remove mock data | 1 | Done | 2026-12-09 |
| Mobile | SW-4352 | Task | Mobile: My Team screen UI | 4 | UNIT TESTING | 2026-12-09 |
| Mobile | SW-4353 | Task | Mobile: My Team screen API integration | 2 | UNIT TESTING | 2026-12-09 |
| Mobile | SW-4354 | Task | Mobile: Team member details screen UI | 3 | UNIT TESTING | 2026-12-09 |
| Mobile | SW-4355 | Task | Mobile: Team member details screen API integration | 4 | UNIT TESTING | 2026-12-09 |
| QA | SW-4438 | Task | QA: Full hierarchy view of reportees and OKRs for managers (PM-01) |  | To Do | 2026-12-16 |

## AI tasks
| # | Area | Title | Repo | Pts |
|---|---|---|---|---|
| AI-1 | Backend | BE: Extend reporting-line endpoint with scope, level tags and lazy branch loading | SW-backend-core | 3 |
| AI-2 | Backend | BE: Widen reporting line to whole department (head) and organisation (CEO) | SW-backend-core | 3 |
| AI-3 | Backend | BE: Add period, objective and key result schemas and GET /v1/periods | SW-Performance-API | 3 |
| AI-4 | Backend | BE: Team summary aggregation and GET /v1/team/summary | SW-Performance-API | 3 |
| AI-5 | Backend | BE: Team members rows endpoint with lazy per-branch loading | SW-Performance-API | 3 |
| AI-6 | Backend | BE: Team tree endpoint with direct, indirect and team avg figures | SW-Performance-API | 2 |
| AI-7 | Backend | BE: Person OKR read endpoint with canEdit for indirect reports | SW-Performance-API | 3 |
| AI-8 | UI | [UI] Build My Team summary panel: scope switch, tiles, status tiles and gauge | starwall-frontend | 3 |
| AI-9 | UI | [UI] Build Team overview expandable list rows | starwall-frontend | 3 |
| AI-10 | UI | [UI] Build list states: branch loading skeletons, long text and no objectives | starwall-frontend | 2 |
| AI-11 | UI | [UI] Build Team hierarchy tree canvas with controls, legend and hint line | starwall-frontend | 3 |
| AI-12 | UI | [UI] Build tree branch expansion with team-size badge and no-objectives card | starwall-frontend | 2 |
| AI-13 | UI | [UI] Build Person OKRs page: objectives and key results | starwall-frontend | 3 |
| AI-14 | UI | [UI] Build Person OKRs page Progress Summary tab | starwall-frontend | 2 |
| AI-15 | UI | [UI] Build My Team empty state | starwall-frontend | 1 |
| AI-16 | UI | [UI] Build View only banner on the person OKR page | starwall-frontend | 1 |
| AI-17 | Frontend | Web: Who can see whom | starwall-frontend | 3 |
| AI-18 | Frontend | Web: Summary panel (My Team) | starwall-frontend | 2 |
| AI-19 | Frontend | Web: Team overview: expandable list | starwall-frontend | 3 |
| AI-20 | Frontend | Web: Team hierarchy: tree view | starwall-frontend | 3 |
| AI-21 | Frontend | Web: Switching views and period | starwall-frontend | 2 |
| AI-22 | Frontend | Web: Opening a person's OKRs | starwall-frontend | 2 |
| AI-23 | Frontend | Web: Empty and edge states | starwall-frontend | 2 |
| AI-24 | QA | QA: Test plan for full hierarchy team view |  | 0 |

## Task by task (to fill in)
| Area | Team task | AI task(s) | Match (Same / Partly / Missing in AI / AI only) | Feedback |
|---|---|---|---|---|
| UI | SW-4237 [UI] Team Hierarchy: page shell and My Team summary panel |  |  |  |
| UI | SW-4238 [UI] Team overview: expandable team list |  |  |  |
| UI | SW-4239 [UI] Team hierarchy: tree view |  |  |  |
| UI | SW-4240 [UI] Team member OKRs and Progress Summary screens |  |  |  |
| UI | SW-4241 [UI] Team Hierarchy: empty and edge states |  |  |  |
| Backend | SW-4314 BE: Reporting-line lookup returning all active employees below a manager |  |  |  |
| Backend | SW-4315 BE: Team hierarchy API returning a manager's team tree with Direct and All levels modes |  |  |  |
| Backend | SW-4316 BE: Team summary boxes API with figures recalculated for Direct or All levels |  |  |  |
| Backend | SW-4317 BE: Team overview list API with each team member's OKR progress for the cycle |  |  |  |
| Backend | SW-4318 BE: Reporting-line access check on team, summary and person OKR APIs |  |  |  |
| Backend | SW-4319 BE: Read-only OKR and progress summary of a team member for their manager |  |  |  |
| Mobile | SW-4352 Mobile: My Team screen UI |  |  |  |
| Mobile | SW-4353 Mobile: My Team screen API integration |  |  |  |
| Mobile | SW-4354 Mobile: Team member details screen UI |  |  |  |
| Mobile | SW-4355 Mobile: Team member details screen API integration |  |  |  |
| Frontend | SW-4363 FE => User Side : Show live data in My Team summary |  |  |  |
| Frontend | SW-4364 FE => User Side : Team overview: expandable list |  |  |  |
| Frontend | SW-4365 FE=> User Side : Load next level on expand |  |  |  |
| Frontend | SW-4366 FE=> User Side : Load team hierarchy tree |  |  |  |
| Frontend | SW-4367 FE=> Users Side : Connect period selector and refresh |  |  |  |
| Frontend | SW-4368 FE => Users Side : Load member OKR details |  |  |  |
| Frontend | SW-4369 FE=> User Side : Make OKRs view-only for indirect reports |  |  |  |
| Frontend | SW-4370 FE => User Side : Handle empty states and errors |  |  |  |
| Frontend | SW-4371 FE => User Side : Remove mock data |  |  |  |
| QA | SW-4438 QA: Full hierarchy view of reportees and OKRs for managers (PM-01) |  |  |  |
