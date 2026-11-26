# DRISHTIQ repository cleanup report

**Date** • 25 November 2026  
**Project** • `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`  
**Git** • The project root is not a Git repository. Tracked and untracked status is unavailable. No Git operation was used.

## Measured cleanup

| Measure | Before | After | Change |
| --- | ---: | ---: | ---: |
| Regular files | 32,648 | 24,872 | -7,776 net |
| Directories | 4,525 | 3,594 | -931 net |
| Apparent project bytes | 3,105,878,308 | 2,957,312,893 | 148,565,415 recovered |
| Allocated project bytes | 3,206,131,712 | 3,036,291,072 | 169,840,640 recovered |

The apparent size decreased by 148.57 MB. The allocated disk usage decreased by 169.84 MB. Counts include the added cleanup records and fresh validation logs, so net file change differs from deleted-file count.

- **937** verified `__pycache__` directories and **7,866** bytecode files were removed. Every directory contained only regular `.pyc` or `.pyo` files and had no symlink. The package environment remained installed.
- **One** `.pytest_cache` directory and its **five** disposable cache files were removed.
- Other temporary files removed • **0**. No `.tmp`, `.temp`, editor swap or incomplete-download candidates existed in the project scan.
- Duplicate files removed • **0**. Build, source, evidence, dependency and historical archive copies remain because the relevant locations are referenced, pinned or needed for reproducibility. Filename similarity alone was not used as a deletion criterion.
- Project files quarantined • **0**. The scan found no unreferenced uncertain project files for which a move was justified.
- Build artifacts removed • **0**. C++ build paths occur in historical manifests and verification code. The legacy frontend `dist` path occurs in integrity checks. The active DRISHTIQ bundle was retained.

The per-file byte size, SHA-256, action and reference check for all 7,871 removed files are in [DRISHTIQ_CLEANUP_MANIFEST.csv](DRISHTIQ_CLEANUP_MANIFEST.csv).

## Verification after cleanup

| Scope | Result |
| --- | --- |
| Active Python release | 327 passed, one explicitly deselected historical pre-B0 `.gitignore` hash assertion |
| Inactive candidate 9 checks | 15 passed |
| Original adversaries against candidate 9 | 5 B4.9.4 and 7 B4.9.6 cases passed |
| Active Python total | **354 passed**, zero unexpected failures |
| Frontend | 110 tests passed, TypeScript passed, Vite build passed |
| C++ Release | 5 of 5 CTest targets passed |
| Compatible original launcher | Loopback startup, DRISHTIQ title, health response and clean shutdown passed |
| DRISHTIQ launcher | 36 Firefox and HTTP checks passed, including desktop and mobile branding, S1/S2, archived charts, offline mode, preview rejection, withheld NAV and clean shutdown |

The first copied Python verification harness resolved two guard fixtures from `deliverables/` and returned **325 passed, 2 failed**. Only its copied root-path calculation was corrected. Its [failing log](evidence/cleanup_verification/python/initial/application.log) and [corrected result](evidence/cleanup_verification/python/application.log) are retained. Original tests and candidate code were not changed. The full verified Python result is 327 + 15 + 5 + 7 = **354 passes**. [Frontend log](evidence/cleanup_verification/frontend.log) · [C++ log](evidence/cleanup_verification/cpp.log) · [browser log](evidence/cleanup_verification/browser/drishtiq.checks.log).

The [post-cleanup integrity receipt](evidence/cleanup_verification/preservation.json) matches the pre-cleanup state. It verifies all **243** prior final-submission file pins, **130** runtime files and **202** sealed research entries. The frozen Ridge hash, protocol registry, account database files, cash, 50 APOLLOHOSP holdings and existing order count matched. The genuine ledger remained at **47 events** with its original head, zero prediction events and zero outcome events. Recorder control remained **OFF** and paused. Candidate 9 remained inactive, unregistered and unapproved. Browser and test fixtures made no new virtual or brokerage orders. The protected `.env` was checked through metadata and was not read.

## Retained structure and known limits

The main project still uses its established layout. Large retained directories include `outputs/` at roughly 1.2 GB, `.venv/` at roughly 640 MB, `hft_engine/` at roughly 513 MB, `research_data/` at roughly 236 MB and `paper_trading/frontend/node_modules/` at roughly 158 MB. Their data, environments and historical receipts support reproducibility. [Project structure](DRISHTIQ_PROJECT_STRUCTURE.md).

The earlier pre-B0 `.gitignore` historical bytes remain unavailable. This is an older baseline discrepancy, and the active ignore rule passed its isolated check in the preceding closure. Current Upstox connectivity and research alpha qualification were outside this file-cleanup scope. The institution and student must still complete the final academic metadata and sign-off listed in the [submission checklist](BTP_SUBMISSION_CHECKLIST.md).

**DRISHTIQ CLEANUP STATUS • COMPLETE**
