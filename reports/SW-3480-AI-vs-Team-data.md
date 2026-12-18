# SW-3480 · Organization Creation by CST Admin and Secure Signup Link
AI tasks vs team tasks · data generated 18 Dec 2026 · AI task list v1 (approved)

## The numbers
| Area | Team | AI |
|---|---|---|
| Backend | 16 tasks / 37 pts | 5 tasks / 14 pts |
| UI | 8 tasks / 11 pts | 3 tasks / 6 pts |
| Frontend | 6 tasks / 12 pts | 6 tasks / 11 pts |
| QA | 2 tasks / 2 pts (1 without pts) | 1 task / 0 pts |
| **Total** | 32 tasks / 62 pts (1 without pts) | 15 tasks / 31 pts |

Area is guessed from the title prefix; check rows marked Other.

## Team tasks (linked with "relates to", ai-generated excluded)
| Area | Key | Type | Title | Pts | Status | Created |
|---|---|---|---|---|---|---|
| Backend | SW-3676 | Task | BE: Restrict POST /organizations to authenticated CST admins only | 1 | Done | 2026-11-04 |
| Backend | SW-3677 | Task | BE: Comment out the public /auth/signup endpoint that creates admin Cognito accounts | 1 | Done | 2026-11-04 |
| Backend | SW-3678 | Task | BE: Validate create organization fields (required, email format, duplicate org name and email) | 2 | Done | 2026-11-04 |
| Backend | SW-3679 | Task | BE: Save organization, admin role and admin user in one transaction | 4 | Done | 2026-11-04 |
| Backend | SW-3680 | Task | BE: Return signup email delivery status in the create organization response | 2 | Done | 2026-11-04 |
| Backend | SW-3681 | Task | BE: Add a signup link email template with organization name and 24-hour expiry | 2 | Done | 2026-11-04 |
| Backend | SW-3682 | Task | BE: Expire signup links after 24 hours and enforce expiry on set password | 2 | Done | 2026-11-04 |
| Backend | SW-3683 | Task | BE: Track used and revoked signup tokens instead of deleting them | 3 | Done | 2026-11-04 |
| Backend | SW-3684 | Task | BE: Revoke previous signup links when a new link is issued | 1 | Done | 2026-11-04 |
| Backend | SW-3685 | Task | BE: Add a public endpoint to check signup link status (valid, invalid, expired, used, replaced, org inactive) | 5 | Done | 2026-11-04 |
| Backend | SW-3686 | Task | BE: Add a CST endpoint to resend the signup link for organizations with no admin | 4 | Done | 2026-11-04 |
| Backend | SW-3687 | Task | BE: Prevent duplicate admin accounts on double submit or the same link on two devices | 3 | Done | 2026-11-04 |
| Backend | SW-3688 | Task | BE: Create the Cognito account before marking the admin password as set | 2 | Done | 2026-11-04 |
| Backend | SW-3689 | Task | BE: Require and save terms acceptance on set password | 2 | Done | 2026-11-04 |
| Backend | SW-3690 | Task | BE: Reject signup links for suspended organizations | 1 | Done | 2026-11-04 |
| Backend | SW-3691 | Task | BE: Rate-limit the signup link status and set password endpoints | 2 | Done | 2026-11-04 |
| UI | SW-3512 | Task | UI: Manage Organizations list page | 1 | Done | 2026-10-28 |
| UI | SW-3513 | Task | UI: Create organization form | 2 | Done | 2026-10-28 |
| UI | SW-3514 | Task | UI: Create organization form validation states | 1 | Done | 2026-10-28 |
| UI | SW-3515 | Task | UI: Organization created and signup link sent feedback | 2 | Done | 2026-10-28 |
| UI | SW-3516 | Task | UI: Email failure states (org created, link could not be sent) | 1 | Done | 2026-10-28 |
| UI | SW-3517 | Task | UI: Resend and copy signup link interactions (tooltip, confirm dialog, link replaced) | 1 | Done | 2026-10-28 |
| UI | SW-3520 | Task | UI: Signup - Accept terms to continue screen | 1 | Done | 2026-10-28 |
| UI | SW-3523 | Task | UI: Shared app shell (sidebar, user card, header) and HK Grotesk typography | 2 | Done | 2026-10-28 |
| Frontend | SW-3763 | Task | FE: CST Admin , Manage Organizations, Signup =>Process | 2 | Done | 2026-11-06 |
| Frontend | SW-3764 | Task | FE: CST Admin , Manage Organizations, Signup =>Create Organization (CST Admin) | 2 | Done | 2026-11-06 |
| Frontend | SW-3765 | Task | FE: CST Admin , Manage Organizations, Signup =>Signup Link | 2 | Done | 2026-11-06 |
| Frontend | SW-3766 | Task | FE: Admin , Manage Organizations, Signup =>Opening the Link | 2 | Done | 2026-11-06 |
| Frontend | SW-3767 | Task | FE: Admin , Manage Organizations, Signup =>Set Password Page | 3 | Done | 2026-11-06 |
| Frontend | SW-3768 | Task | FE: Admin , Manage Organizations, Signup =>After Setting the Password | 1 | Done | 2026-11-06 |
| QA | SW-3661 | Task | QA: Organization Creation by CST Admin and Secure Signup Link (4) |  | Done | 2026-11-04 |
| QA | SW-3692 | Task | BE: Add signup token used and revoked columns on staging, QA, UAT and prod via manual SQL | 2 | Done | 2026-11-04 |

## AI tasks
| # | Area | Title | Repo | Pts |
|---|---|---|---|---|
| AI-1 | Backend | BE: Guarded create organization endpoint with 409s and signupEmailSent | SW-backend-core | 3 |
| AI-2 | Backend | BE: Signup Link | SW-backend-core | 3 |
| AI-3 | Backend | BE: Return link state and read-only details from setpassword/status | SW-backend-core | 3 |
| AI-4 | Backend | BE: Complete set password once with termsAccepted | SW-backend-core | 3 |
| AI-5 | Backend | BE: Active tab lists Provisioned — No Users organizations | SW-backend-core | 2 |
| AI-6 | UI | [UI] Link state screens: invalid, replaced, expired, used, inactive, error | sw-cst | 2 |
| AI-7 | UI | [UI] Set password form with read-only organization details | sw-cst | 3 |
| AI-8 | UI | [UI] Account ready success screen with Sign in button | sw-cst | 1 |
| AI-9 | Frontend | CST: Opening the Link | sw-cst | 3 |
| AI-10 | Frontend | CST: Set Password Page | sw-cst | 2 |
| AI-11 | Frontend | CST: After Setting the Password | sw-cst | 2 |
| AI-12 | Frontend | CST: Signup Link | sw-cst | 2 |
| AI-13 | Frontend | CST: Why This Change | sw-cst | 1 |
| AI-14 | Frontend | Web: Why This Change | starwall-frontend | 1 |
| AI-15 | QA | QA: Test plan for organization creation and signup link |  | 0 |

## Task by task (to fill in)
| Area | Team task | AI task(s) | Match (Same / Partly / Missing in AI / AI only) | Feedback |
|---|---|---|---|---|
| UI | SW-3512 UI: Manage Organizations list page |  |  |  |
| UI | SW-3513 UI: Create organization form |  |  |  |
| UI | SW-3514 UI: Create organization form validation states |  |  |  |
| UI | SW-3515 UI: Organization created and signup link sent feedback |  |  |  |
| UI | SW-3516 UI: Email failure states (org created, link could not be sent) |  |  |  |
| UI | SW-3517 UI: Resend and copy signup link interactions (tooltip, confirm dialog, link replaced) |  |  |  |
| UI | SW-3520 UI: Signup - Accept terms to continue screen |  |  |  |
| UI | SW-3523 UI: Shared app shell (sidebar, user card, header) and HK Grotesk typography |  |  |  |
| QA | SW-3661 QA: Organization Creation by CST Admin and Secure Signup Link (4) |  |  |  |
| Backend | SW-3676 BE: Restrict POST /organizations to authenticated CST admins only |  |  |  |
| Backend | SW-3677 BE: Comment out the public /auth/signup endpoint that creates admin Cognito accounts |  |  |  |
| Backend | SW-3678 BE: Validate create organization fields (required, email format, duplicate org name and email) |  |  |  |
| Backend | SW-3679 BE: Save organization, admin role and admin user in one transaction |  |  |  |
| Backend | SW-3680 BE: Return signup email delivery status in the create organization response |  |  |  |
| Backend | SW-3681 BE: Add a signup link email template with organization name and 24-hour expiry |  |  |  |
| Backend | SW-3682 BE: Expire signup links after 24 hours and enforce expiry on set password |  |  |  |
| Backend | SW-3683 BE: Track used and revoked signup tokens instead of deleting them |  |  |  |
| Backend | SW-3684 BE: Revoke previous signup links when a new link is issued |  |  |  |
| Backend | SW-3685 BE: Add a public endpoint to check signup link status (valid, invalid, expired, used, replaced, org inactive) |  |  |  |
| Backend | SW-3686 BE: Add a CST endpoint to resend the signup link for organizations with no admin |  |  |  |
| Backend | SW-3687 BE: Prevent duplicate admin accounts on double submit or the same link on two devices |  |  |  |
| Backend | SW-3688 BE: Create the Cognito account before marking the admin password as set |  |  |  |
| Backend | SW-3689 BE: Require and save terms acceptance on set password |  |  |  |
| Backend | SW-3690 BE: Reject signup links for suspended organizations |  |  |  |
| Backend | SW-3691 BE: Rate-limit the signup link status and set password endpoints |  |  |  |
| QA | SW-3692 BE: Add signup token used and revoked columns on staging, QA, UAT and prod via manual SQL |  |  |  |
| Frontend | SW-3763 FE: CST Admin , Manage Organizations, Signup =>Process |  |  |  |
| Frontend | SW-3764 FE: CST Admin , Manage Organizations, Signup =>Create Organization (CST Admin) |  |  |  |
| Frontend | SW-3765 FE: CST Admin , Manage Organizations, Signup =>Signup Link |  |  |  |
| Frontend | SW-3766 FE: Admin , Manage Organizations, Signup =>Opening the Link |  |  |  |
| Frontend | SW-3767 FE: Admin , Manage Organizations, Signup =>Set Password Page |  |  |  |
| Frontend | SW-3768 FE: Admin , Manage Organizations, Signup =>After Setting the Password |  |  |  |
