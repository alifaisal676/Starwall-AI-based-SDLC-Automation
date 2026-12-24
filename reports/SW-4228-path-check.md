# SW-4228: how trustworthy are the file paths? (one section per run)

verified = the code finder opened the file · in docs = named in the repo's CLAUDE.md · new = a file the design creates · unverified = an existing file nobody opened or documented (possible guess)

## Summary

| run | paths | existing-file paths | trusted (verified + in docs) | trusted % | unverified | wrong repo | new in existing folder | new in new folder | repos |
|---|---|---|---|---|---|---|---|---|---|
| BEFORE (11 Dec code, old CLAUDE.md) | 22 | 12 | 12 | 100% | 0 | 0 | 2 | 8 | SW-Performance-API, SW-backend-core, starwall-frontend, sw-admin, sw-feeds |
| AFTER (today, new CLAUDE.md) | 22 | 13 | 13 | 100% | 0 | 0 | 5 | 4 | SW-backend-core, sw-admin |

## BEFORE (11 Dec code, old CLAUDE.md): 2026-12-24T10:36

Code read from: SW-backend-core @ ae73f748dad1 (ae73f748), sw-feeds @ 3e37e4b17a51 (3e37e4b1), sw-admin @ d32bb8d0bfac (d32bb8d0), SW-Performance-API @ f532a8ade0ac (f532a8ad), starwall-frontend @ da76262b41f8 (da76262b)

| where | repo | path | check |
|---|---|---|---|
| design | SW-backend-core | `src/survey/structure/survey-structure.ts` | verified |
| design | SW-backend-core | `src/survey/dto/survey-structure.dto.ts` | verified |
| design | SW-backend-core | `src/survey/structure/survey-structure.service.ts` | verified |
| design | SW-backend-core | `src/survey/results/score-engine.ts` | verified |
| design | SW-backend-core | `src/survey/results/survey-dashboard.service.ts` | verified |
| design | SW-backend-core | `src/survey/dto/survey-dashboard.dto.ts` | verified |
| design | SW-backend-core | `src/survey/survey.controller.ts` | verified |
| design | SW-backend-core | `src/survey/structure/super-index.spec.ts` | new (existing folder) |
| design | SW-backend-core | `src/survey/results/score-engine.super-index.spec.ts` | new (existing folder) |
| design | sw-admin | `src/app/pages/survey/survey-manage/model/survey.model.ts` | verified |
| design | sw-admin | `src/app/pages/survey/survey-manage/enums/survey.ts` | verified |
| design | sw-admin | `src/app/pages/survey/survey-manage/index-step/index-step.component.ts` | new (new folder) |
| design | sw-admin | `src/app/pages/survey/survey-manage/index-step/index-step.component.html` | new (new folder) |
| design | sw-admin | `src/app/pages/survey/survey-manage/index-step/index-step.component.scss` | new (new folder) |
| design | sw-admin | `src/app/pages/survey/survey-manage/super-index-picker/super-index-picker.component.ts` | new (new folder) |
| design | sw-admin | `src/app/pages/survey/survey-manage/super-index-picker/super-index-picker.component.html` | new (new folder) |
| design | sw-admin | `src/app/pages/survey/survey-manage/super-index-picker/super-index-picker.component.scss` | new (new folder) |
| design | sw-admin | `src/app/pages/survey/survey-manage/survey-manage.component.ts` | verified |
| design | sw-admin | `src/app/pages/survey/service/survey.service.ts` | verified |
| design | sw-admin | `src/app/pages/survey/survey-status/index-gauge-card/index-gauge-card.component.ts` | new (new folder) |
| design | sw-admin | `src/app/pages/survey/survey-status/index-gauge-card/index-gauge-card.component.html` | new (new folder) |
| design | sw-admin | `src/app/pages/survey/survey-status/survey-status.component.ts` | verified |

## AFTER (today, new CLAUDE.md): 2026-12-24T10:42

Code read from: SW-backend-core @ staging (19bdaa2b), sw-admin @ staging (53dfa73c)

| where | repo | path | check |
|---|---|---|---|
| design | SW-backend-core | `src/survey/structure/survey-structure.ts` | verified |
| design | SW-backend-core | `src/survey/dto/survey-structure.dto.ts` | verified |
| design | SW-backend-core | `src/survey/structure/survey-structure.service.ts` | verified |
| design | SW-backend-core | `src/survey/results/score-engine.ts` | verified |
| design | SW-backend-core | `src/survey/dto/survey-dashboard.dto.ts` | verified |
| design | SW-backend-core | `src/survey/results/survey-dashboard.service.ts` | verified |
| design | SW-backend-core | `src/survey/ai/survey-ai-ask.service.ts` | verified |
| design | SW-backend-core | `src/survey/structure/survey-structure.spec.ts` | new (existing folder) |
| design | SW-backend-core | `src/survey/results/score-engine.spec.ts` | new (existing folder) |
| design | sw-admin | `src/app/pages/survey/survey-manage/model/survey-structure.model.ts` | new (existing folder) |
| design | sw-admin | `src/app/pages/survey/survey-manage/enums/survey.ts` | verified |
| design | sw-admin | `src/app/pages/survey/survey-manage/survey-index-step/survey-index-step.component.ts` | new (new folder) |
| design | sw-admin | `src/app/pages/survey/survey-manage/survey-index-step/survey-index-step.component.html` | new (new folder) |
| design | sw-admin | `src/app/pages/survey/survey-manage/survey-index-step/super-index-picker/super-index-picker.component.ts` | new (new folder) |
| design | sw-admin | `src/app/pages/survey/survey-manage/survey-index-step/super-index-picker/super-index-picker.component.html` | new (new folder) |
| design | sw-admin | `src/app/pages/survey/survey-manage/survey-manage.component.ts` | verified |
| design | sw-admin | `src/app/pages/survey/survey-manage/survey-manage.component.html` | new (existing folder) |
| design | sw-admin | `src/app/pages/survey/survey-manage/model/survey.model.ts` | verified |
| design | sw-admin | `src/app/pages/survey/service/survey.service.ts` | verified |
| design | sw-admin | `src/app/pages/survey/survey-results-dashboard/model/survey-results.model.ts` | verified |
| design | sw-admin | `src/app/pages/survey/survey-results-dashboard/survey-gauge/survey-gauge.component.ts` | verified |
| design | sw-admin | `src/app/pages/survey/survey-results-dashboard/survey-gauge/survey-gauge.component.html` | new (existing folder) |

