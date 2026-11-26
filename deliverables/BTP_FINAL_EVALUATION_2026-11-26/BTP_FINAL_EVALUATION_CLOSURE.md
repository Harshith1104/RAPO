# DRISHTIQ final BTP evaluation closure

**Evaluation date** • 26 November 2026  
**Verification date** • 25 November 2026

DRISHTIQ is ready for the offline technical demonstration. The report and presentation explain the implemented application, the archived quantitative results and the evidence still needed for stronger research claims. Institutional metadata and sign-off remain open.

## Branding and production application

The staged release displays DRISHTIQ in the browser title, wordmark, navigation, Strategy Lab, offline banner and footer. Both launch paths served the same validated JavaScript, CSS and favicon through the loopback FastAPI server. The staged migration preserves module names, API routes, database schemas, environment keys and earlier research references. [Branding changes and screenshots](DRISHTIQ_BRANDING_MIGRATION.md) · [Served asset hashes](evidence/browser/served_assets.json).

Firefox verified the dashboard, historical ranking and price charts, Strategy Lab, saved S1/S2 targets, allocation-risk views, archived HMM and challenger views, and rebalance preview. The 36 checks covered desktop and mobile, exact served assets, avoidance of invalid historical account/activity requests and a clean browser console. Missing quotes withheld NAV and trade quantities. The expired target stayed expired. Stale quote rejection passed with an isolated backend fixture. The production rehearsal used archived market observations and one preview-only POST. Both launch paths shut down cleanly. [Browser checks](evidence/browser/browser-rehearsal.json) · [Technical verification](evidence/TECHNICAL_VERIFICATION.md).

## Tests and original failure disposition

| Verification | Fresh result |
| --- | --- |
| Application, API, market-data, preview, numerical and release guards | 327 passed |
| Independent candidate-9 acceptance suite | 15 passed on isolated fixtures |
| Candidate-9 replay of earlier recorder adversaries | 12 passed, comprising all 11 previously failing cases and one previously passing parameter |
| Active Python total | **354 passed, zero failures, errors, skips or xfails. One explicit historical deselection** |
| Archived B4.9.1 strict expected failures | Seven reproduced separately with zero unexpected passes |
| Frontend tests, TypeScript and Vite | 110 passed. TypeScript and production build exited zero |
| C++ Release | Five of five targets passed |
| Firefox production rehearsal | 36 of 36 checks passed |

The 24 November receipt retains its original 924 passes, 19 failures and seven expected failures. The 11 older recorder failures passed when their original assertions were routed through inactive candidate 9. Five historical frontend assertions were traced to archived bytes matching the old hash. The current frontend matches the verified 24 November preimage. One original pre-B0 `.gitignore` version remains unavailable and its historical hash difference remains unresolved. The current ignore rule passed for both credential-file paths in an isolated Git test. The two remaining failures were test-input defects. A recorded acquisition clock and complete quote identity repaired the fixtures while preserving their assertions. The seven prior strict expected failures stay attributed to the earlier recorder. [All 19 dispositions and seven xfail reasons](evidence/python/LEGACY_DISPOSITION.md) · [Machine-readable receipt](evidence/final_test_results/python_result.json) · [Commands, selections and exit codes](evidence/TECHNICAL_VERIFICATION.md).

## Account and research integrity

All 130 runtime hashes and all 202 sealed artifact hashes matched. The existing protocol registry, approval references, frozen Ridge, genuine ledger and account databases were unchanged. Candidate 9 remained inactive, unregistered and unapproved. The recorder remained OFF and paused. The verified genuine ledger held 47 linked events with head `4541d37982d2e8771160c277fb43f3300015a61abc8b7d57d3533b226090774b` and zero predictions or outcomes. The frozen Ridge SHA-256 remained `e4e785284479ef8774b148ab28450286f63fe098a9bbc35e3af38fddb2b8adc1`.

The account retained ₹613,889.27 cash, 50 APOLLOHOSP shares and one pre-existing virtual order. Zero virtual or brokerage orders were placed. Credential metadata and the ignore rule were checked. Current Upstox connectivity was not tested in this offline release. [Before](evidence/integrity/state_before.json) · [After](evidence/integrity/state_after.json) · [Final preservation](evidence/integrity/final_preservation.json).

The archived RAMA-Rank study reported mean rank IC **+0.049566** over 544 dates, with a 95% block interval **−0.00743 to +0.10761**. The interval includes zero. Matched historical S2 and S1 estimated daily volatility was **0.708320%** and **0.803210%** under the shared covariance. HMM S3 remained blocked with **15/30** qualified names and **374/537** covariance dates lacking required coverage. Earlier exploratory volume improvement was **−0.000420 IC**, **p ≈ 0.769**, over **723** paired dates. AX2 recovered 128 source rows while **0/16** pilot names passed historical qualification. Strict AX2 B2 and V1 fits remained at zero. These results leave prospective alpha inconclusive. [Numerical verification](evidence/research_numeric_drishtiq.json) · [Source register](BTP_EVIDENCE_REGISTER.csv).

## Academic and submission package

The report Markdown, DOCX and 16-page PDF include the requested chapters, references, evidence tables and seven embedded figures. The 15-slide PPTX and PDF include the architecture and four genuine application captures. Every final PDF page and slide was rendered and visually inspected. The independent file check reopened both Office archives and the PDFs. The team names, register numbers and guide are sourced from both earlier BTP title slides. The formal department label, institution, academic year, guide designation, approved acknowledgement and applicable institutional signatures await confirmation. [Document verification](evidence/academic_verification.json) · [Metadata](BTP_FINAL_METADATA_REQUIRED.md).

| Deliverable | Files |
| --- | --- |
| Academic report | [PDF](BTP_FINAL_REPORT.pdf) · [DOCX](BTP_FINAL_REPORT.docx) · [Markdown](BTP_FINAL_REPORT.md) |
| Evaluation presentation | [PDF](BTP_EVALUATION_PRESENTATION.pdf) · [PPTX](BTP_EVALUATION_PRESENTATION.pptx) · [7–8 minute speaker notes](BTP_PRESENTATION_SPEAKER_NOTES.md) |
| Demonstration | [Timed script](BTP_7_MINUTE_DEMO_SCRIPT.md) · [Runbook](BTP_DEMO_RUNBOOK.md) · [Troubleshooting](BTP_DEMO_TROUBLESHOOTING.md) |
| Viva | [66 questions](BTP_VIVA_QUESTIONS_AND_ANSWERS.md) · [Revision sheet](BTP_ONE_PAGE_REVISION_SHEET.md) · [Glossary](BTP_TECHNICAL_GLOSSARY.md) |
| Verification and submission | [Completion audit](BTP_COMPLETION_AUDIT.md) · [Evidence register](BTP_EVIDENCE_REGISTER.csv) · [Reproducibility](BTP_REPRODUCIBILITY_GUIDE.md) · [Checklist](BTP_SUBMISSION_CHECKLIST.md) · [SHA-256 manifest](evidence/final_test_results/submission_sha256_2026-11-25.json) |

Run the following from the repository root, then open **http://127.0.0.1:8000/**. Stop the foreground process with Ctrl+C. The original launcher remains supported and was verified.

```bash
./deliverables/BTP_FINAL_EVALUATION_2026-11-26/START_DRISHTIQ.sh
```

The team must confirm the remaining institutional fields, add the approved front matter and signatures where required, re-export the final PDFs, rehearse the spoken presentation and complete the prescribed submission. The screenshots and PDFs support the offline fallback.

## Independent readiness statuses

- **DRISHTIQ BRANDING: COMPLETE**
- **TECHNICAL DEMO: READY**
- **ACTIVE SOFTWARE TESTS: PASS**
- **ACADEMIC REPORT: METADATA PENDING**
- **PRESENTATION: READY**
- **VIVA PREPARATION: READY**
- **RESEARCH VALIDITY: INCONCLUSIVE**
- **LIVE MARKET CONNECTION: NOT VERIFIED**
- **FINAL BTP SUBMISSION: HUMAN ACTION REQUIRED**
