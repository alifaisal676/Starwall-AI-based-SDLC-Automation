# SW-4229: how trustworthy are the file paths? (one section per run)

verified = the code finder opened the file · in docs = named in the repo's CLAUDE.md · new = a file the design creates · unverified = an existing file nobody opened or documented (possible guess)

## Summary

| run | paths | existing-file paths | trusted (verified + in docs) | trusted % | unverified | wrong repo | new in existing folder | new in new folder | repos |
|---|---|---|---|---|---|---|---|---|---|
| run 1 | 12 | 6 | 6 | 100% | 0 | 0 | 4 | 2 | SW-backend-core, sw-admin |

## run 1: 2026-12-18T18:28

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

