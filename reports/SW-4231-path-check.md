# SW-4231: how trustworthy are the file paths? (one section per run)

verified = the code finder opened the file · in docs = named in the repo's CLAUDE.md · new = a file the design creates · unverified = an existing file nobody opened or documented (possible guess)

## Summary

| run | paths | existing-file paths | trusted (verified + in docs) | trusted % | unverified | wrong repo | new in existing folder | new in new folder | repos |
|---|---|---|---|---|---|---|---|---|---|
| 18 Dec: live branches + old docs | 28 | 17 | 17 | 100% | 0 | 0 | 9 | 2 | SW-backend-core, sw-admin, sw-feeds |
| 18 Dec: old code + old docs | 17 | 14 | 14 | 100% | 0 | 0 | 1 | 2 | SW-backend-core, sw-admin, sw-feeds |
| today: new code + new docs | 12 | 10 | 10 | 100% | 0 | 0 | 1 | 1 | SW-backend-core, sw-admin, sw-feeds |
| CLEAN: old code + new docs | 22 | 17 | 17 | 100% | 0 | 0 | 2 | 3 | SW-backend-core, sw-admin, sw-feeds |

## 18 Dec: live branches + old docs: 2026-12-18T16:55

Code read from: SW-backend-core @ staging (2d0398df), sw-feeds @ staging (ca0c3532), sw-admin @ production (32165fb3)

| where | repo | path | check |
|---|---|---|---|
| design | SW-backend-core | `src/organizations/entity/organization.entity.ts` | new (existing folder) |
| design | SW-backend-core | `src/organizations/entity/personal-points-distribution-history.entity.ts` | verified |
| design | SW-backend-core | `src/organizations/personal-points-setting.controller.ts` | new (existing folder) |
| design | SW-backend-core | `src/organizations/services/personal-points-setting.service.ts` | new (new folder) |
| design | SW-backend-core | `src/organizations/dto/personal-points-setting.dto.ts` | new (existing folder) |
| design | SW-backend-core | `src/users/personal-points-transfer.controller.ts` | new (existing folder) |
| design | SW-backend-core | `src/users/personal-points-transfer.service.ts` | verified |
| design | SW-backend-core | `src/users/dto/personal-points-transfer.dto.ts` | verified |
| design | SW-backend-core | `src/points/points-lifecycle.controller.ts` | verified |
| design | SW-backend-core | `src/points/points-lifecycle.service.ts` | verified |
| design | SW-backend-core | `src/points/dto/points-ledger-filter.dto.ts` | verified |
| design | SW-backend-core | `src/points/dto/distribution-report-filter.dto.ts` | verified |
| design | SW-backend-core | `src/points/points-lifecycle-personal.spec.ts` | new (existing folder) |
| design | SW-backend-core | `src/organizations/feeds-configuration-personal-points.spec.ts` | new (existing folder) |
| design | SW-backend-core | `src/users/personal-points-transfer.service.spec.ts` | new (existing folder) |
| design | sw-feeds | `src/feeds/feeds.service.ts` | new (existing folder) |
| design | sw-feeds | `src/feeds/dto/postDto.dto.ts` | verified |
| design | sw-feeds | `src/feeds/schema/feeds.schema.ts` | verified |
| design | sw-feeds | `src/analytics/analytics.service.ts` | new (existing folder) |
| design | sw-feeds | `src/analytics/analytics.controller.ts` | verified |
| design | sw-admin | `src/app/pages/points/points-lifecycle-layout/config/total-distributed.config.ts` | verified |
| design | sw-admin | `src/app/pages/points/points-lifecycle-layout/model/tab-config.interface.ts` | verified |
| design | sw-admin | `src/app/pages/points/points-lifecycle-layout/service/points-lifecycle.service.ts` | verified |
| design | sw-admin | `src/app/pages/points/points-lifecycle-layout/components/points-lifecycle-listing/points-lifecycle-listing.component.ts` | verified |
| design | sw-admin | `src/app/pages/points/points-lifecycle-layout/components/points-lifecycle-tabs/points-lifecycle-subtabs/points-lifecycle-subtabs.component.ts` | verified |
| design | sw-admin | `src/app/pages/reported-posts/service/report-post.service.ts` | verified |
| design | sw-admin | `src/app/pages/reported-posts/personal-points-setting/personal-points-setting.component.ts` | new (new folder) |
| design | sw-admin | `src/app/pages/reported-posts/post/post-feed.component.ts` | verified |

## 18 Dec: old code + old docs: 2026-12-18T18:21

Code read from: SW-backend-core @ 0d156c785c4a (0d156c78), sw-feeds @ 3e37e4b17a51 (3e37e4b1), sw-admin @ d32bb8d0bfac (d32bb8d0)

| where | repo | path | check |
|---|---|---|---|
| design | SW-backend-core | `src/feed-configurations/entity/feed-configurations.ts` | verified |
| design | SW-backend-core | `src/feed-configurations/feed-configurations.controller.ts` | verified |
| design | SW-backend-core | `src/users/entity/personalPoints.entity.ts` | verified |
| design | SW-backend-core | `src/points/dto/points-ledger-filter.dto.ts` | verified |
| design | SW-backend-core | `src/points/points-lifecycle.controller.ts` | verified |
| design | SW-backend-core | `src/points/personal-points-transfer.service.ts` | new (existing folder) |
| design | sw-feeds | `src/feeds/dto/postDto.dto.ts` | verified |
| design | sw-feeds | `src/feeds/schema/feeds.schema.ts` | verified |
| design | sw-feeds | `src/feeds/feeds.controller.ts` | verified |
| design | sw-feeds | `src/feeds/personal-points/personal-points.service.ts` | new (new folder) |
| design | sw-feeds | `src/analytics/analytics.service.ts` | verified |
| design | sw-admin | `src/app/pages/points/points-lifecycle-layout/config/total-distributed.config.ts` | verified |
| design | sw-admin | `src/app/pages/points/points-lifecycle-layout/service/points-lifecycle.service.ts` | verified |
| design | sw-admin | `src/app/pages/points/points-lifecycle-layout/points-lifecycle-layout.component.ts` | verified |
| design | sw-admin | `src/app/pages/reported-posts/service/report-post.service.ts` | verified |
| design | sw-admin | `src/app/pages/reported-posts/personal-points-setting/personal-points-setting.component.ts` | new (new folder) |
| design | sw-admin | `src/app/pages/reported-posts/recognition-card/recognition-card.component.ts` | verified |

## today: new code + new docs: 2026-12-24T11:24

Code read from: SW-backend-core @ staging (19bdaa2b), sw-admin @ staging (53dfa73c), sw-feeds @ staging (81a06149)

| where | repo | path | check |
|---|---|---|---|
| design | SW-backend-core | `src/points/dto/points-ledger-filter.dto.ts` | verified |
| design | SW-backend-core | `src/points/points-lifecycle.service.ts` | verified |
| design | SW-backend-core | `src/users/personal-points-summary.controller.ts` | new (existing folder) |
| design | sw-feeds | `src/feeds/feeds.service.ts` | verified |
| design | sw-feeds | `src/feeds/schema/feeds.schema.ts` | verified |
| design | sw-admin | `src/app/pages/reported-posts/service/report-post.service.ts` | verified |
| design | sw-admin | `src/app/pages/reported-posts/post/personal-points/personal-points-selector.component.ts` | new (new folder) |
| design | sw-admin | `src/app/pages/points/points-lifecycle-layout/config/total-distributed.config.ts` | verified |
| design | sw-admin | `src/app/pages/points/points-lifecycle-layout/service/points-lifecycle.service.ts` | verified |
| design | sw-admin | `src/app/pages/points/points-lifecycle-layout/components/points-lifecycle-search-filter/points-lifecycle-search-filter.component.ts` | verified |
| design | sw-admin | `src/app/pages/reported-posts/post-feed-configuration/post-feed-configuration.component.ts` | verified |
| design | sw-admin | `src/app/pages/reported-posts/post-feed-configuration/post-feed-configuration.component.html` | verified |

## CLEAN: old code + new docs: 2026-12-24T11:40

Code read from: SW-backend-core @ 0d156c785c4a (0d156c78), sw-admin @ d32bb8d0bfac (d32bb8d0), sw-feeds @ 3e37e4b17a51 (3e37e4b1)

| where | repo | path | check |
|---|---|---|---|
| design | SW-backend-core | `src/organizations/entity/organization.entity.ts` | verified |
| design | SW-backend-core | `src/organizations/controllers/recognition-settings.controller.ts` | new (new folder) |
| design | SW-backend-core | `src/organizations/services/recognition-settings.service.ts` | new (new folder) |
| design | SW-backend-core | `src/users/entity/personalPoints.entity.ts` | verified |
| design | SW-backend-core | `src/points/personal-points-transfer.service.ts` | new (existing folder) |
| design | SW-backend-core | `src/points/personal-points-transfer.controller.ts` | new (existing folder) |
| design | SW-backend-core | `src/points/dto/points-ledger-filter.dto.ts` | verified |
| design | SW-backend-core | `src/points/points-lifecycle.service.ts` | verified |
| design | SW-backend-core | `src/points/points-lifecycle.controller.ts` | verified |
| design | sw-feeds | `src/feeds/dto/postDto.dto.ts` | verified |
| design | sw-feeds | `src/feeds/schema/feeds.schema.ts` | verified |
| design | sw-feeds | `src/feeds/schema/feeds.interface.ts` | verified |
| design | sw-feeds | `src/feeds/services/personal-points-client.service.ts` | new (new folder) |
| design | sw-feeds | `src/feeds/feeds.service.ts` | verified |
| design | sw-feeds | `src/feeds/feeds.controller.ts` | verified |
| design | sw-feeds | `src/analytics/analytics.service.ts` | verified |
| design | sw-admin | `src/app/pages/points/points-lifecycle-layout/config/total-distributed.config.ts` | verified |
| design | sw-admin | `src/app/pages/points/points-lifecycle-layout/components/points-lifecycle-listing/points-lifecycle-listing.component.ts` | verified |
| design | sw-admin | `src/app/pages/points/points-lifecycle-layout/service/points-lifecycle.service.ts` | verified |
| design | sw-admin | `src/app/pages/points/points-lifecycle-layout/points-lifecycle-layout.component.ts` | verified |
| design | sw-admin | `src/app/pages/reported-posts/post-feed-configuration/post-feed-configuration.component.ts` | verified |
| design | sw-admin | `src/app/pages/reported-posts/service/report-post.service.ts` | verified |

