# SW-4229: how trustworthy are the file paths? (one section per run)

verified = the code finder opened the file · in docs = named in the repo's CLAUDE.md · new = a file the design creates · unverified = an existing file nobody opened or documented (possible guess)

## Summary

| run | paths | existing-file paths | trusted (verified + in docs) | trusted % | unverified | wrong repo | new in existing folder | new in new folder | repos |
|---|---|---|---|---|---|---|---|---|---|
| 18 Dec: old code + old docs | 12 | 6 | 6 | 100% | 0 | 0 | 4 | 2 | SW-backend-core, sw-admin |
| today: new code + new docs | 13 | 11 | 11 | 100% | 0 | 0 | 2 | 0 | SW-backend-core, sw-admin |
| CLEAN: old code + new docs | 12 | 5 | 5 | 100% | 0 | 0 | 5 | 2 | SW-backend-core, sw-admin |

## 18 Dec: old code + old docs: 2026-12-18T18:28

Code read from: SW-backend-core @ 0d156c785c4a (0d156c78), sw-admin @ d32bb8d0bfac (d32bb8d0)

| where | repo | path | check |
|---|---|---|---|
| design | SW-backend-core | `src/survey/ai/survey-ai.controller.ts` | new (existing folder) |
| design | SW-backend-core | `src/survey/ai/ask-ai.dto.ts` | new (existing folder) |
| design | SW-backend-core | `src/survey/ai/survey-ai.service.ts` | new (existing folder) |
| design | SW-backend-core | `src/survey/ai/results-context.service.ts` | new (existing folder) |
| design | SW-backend-core | `src/openai/openai/openai.service.ts` | verified |
| design | SW-backend-core | `src/openai/openai.module.ts` | verified |
| design | SW-backend-core | `src/survey/survey.module.ts` | verified |
| design | sw-admin | `src/app/pages/survey/service/survey.service.ts` | verified |
| design | sw-admin | `src/app/pages/survey/survey-ai-panel/survey-ai-panel.component.ts` | new (new folder) |
| design | sw-admin | `src/app/pages/survey/survey-ai-panel/survey-ai-panel.component.html` | new (new folder) |
| design | sw-admin | `src/app/pages/survey/survey-status/survey-status.component.html` | verified |
| design | sw-admin | `src/app/pages/survey/survey.module.ts` | verified |

## today: new code + new docs: 2026-12-24T11:17

Code read from: sw-admin @ staging (53dfa73c), SW-backend-core @ staging (19bdaa2b)

| where | repo | path | check |
|---|---|---|---|
| design | sw-admin | `src/app/pages/survey/survey-results-dashboard/survey-starwall-ai/survey-starwall-ai.component.ts` | verified |
| design | sw-admin | `src/app/pages/survey/survey-results-dashboard/model/survey-ai.model.ts` | verified |
| design | sw-admin | `src/app/pages/survey/survey-results-dashboard/service/survey-results.service.ts` | verified |
| design | sw-admin | `src/app/pages/survey/survey-results-dashboard/util/survey-ai.util.ts` | verified |
| design | sw-admin | `src/app/pages/survey/survey-results-dashboard/survey-ai-chart/survey-ai-chart.component.ts` | verified |
| design | sw-admin | `src/app/pages/survey/survey-results-dashboard/service/survey-ai-answer-pdf.service.ts` | verified |
| design | SW-backend-core | `src/survey/survey-dashboard.controller.ts` | verified |
| design | SW-backend-core | `src/survey/ai/survey-ai-ask.service.ts` | verified |
| design | SW-backend-core | `src/survey/ai/survey-ai-summary.service.ts` | verified |
| design | SW-backend-core | `src/survey/dto/survey-ai.dto.ts` | verified |
| design | SW-backend-core | `src/survey/ai/survey-ai-anonymity.ts` | new (existing folder) |
| design | SW-backend-core | `src/survey/ai/survey-ai-comparison.ts` | new (existing folder) |
| task | SW-backend-core | `src/survey/survey.module.ts` | verified |

## CLEAN: old code + new docs: 2026-12-24T11:33

Code read from: SW-backend-core @ 0d156c785c4a (0d156c78), sw-admin @ d32bb8d0bfac (d32bb8d0)

| where | repo | path | check |
|---|---|---|---|
| design | SW-backend-core | `src/survey/ai/survey-ai.controller.ts` | new (existing folder) |
| design | SW-backend-core | `src/survey/ai/survey-ai.service.ts` | new (existing folder) |
| design | SW-backend-core | `src/survey/ai/survey-ai-evidence.service.ts` | new (existing folder) |
| design | SW-backend-core | `src/survey/ai/survey-ai-guard.service.ts` | new (existing folder) |
| design | SW-backend-core | `src/survey/ai/dto/survey-ai.dto.ts` | new (new folder) |
| design | SW-backend-core | `src/survey/survey.module.ts` | verified |
| design | SW-backend-core | `src/compat/dispatcher.provider.ts` | verified |
| design | SW-backend-core | `src/survey/results/survey-dashboard.service.ts` | verified |
| design | sw-admin | `src/app/pages/survey/service/survey-ai.service.ts` | new (existing folder) |
| design | sw-admin | `src/app/pages/survey/survey-ai-panel/survey-ai-panel.component.ts` | new (new folder) |
| design | sw-admin | `src/app/pages/survey/survey.module.ts` | verified |
| design | sw-admin | `src/app/pages/survey/survey-status/survey-status.component.ts` | verified |

