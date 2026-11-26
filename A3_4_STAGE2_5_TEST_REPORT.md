# Executed provenance correctness and preservation tests

Audit date: 21 October 2026 (Asia/Calcutta). NSE is acknowledged as the origin of its policy, circular and archive content. Local supplier data retain their original non-commercial research licence. No historical quotes recovered by inference.

| name | command | exit_code | summary |
| --- | --- | --- | --- |
| all_python_tests | /home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/.venv/bin/python -m pytest -q | 0 | 224 passed, 30 warnings in 32.00s |
| cpp_release_build | cmake --build hft_engine/build-release -j2 | 0 |  |
| cpp_release_tests | ctest --test-dir hft_engine/build-release --output-on-failure | 0 | 100% tests passed out of 5 |

Existing files hash-identical: 674. Inventory was made before the first network request/data audit and covers archived reports/results, Phase 5/6 Python, Stage 1/2, repair source, matching/replay source and existing raw/normalized source files. Build/cache artifacts are excluded from immutable source inventory. Full source/input/output hashes are recorded in validation_receipt.json and completion_receipt.json. No git repository metadata exists.

Adversarial cases executed: split-adjusted OHLC falsely named raw; independent volume mismatches; invalid/nonpositive/nonfinite/nonexistent OHLC; split and bonus share/value conservation; dividend price versus entitlement returns; unsupported rights/demerger/suspension; mixed cash legs; next-session publication delay and actual later ingestion; canonical missing/nontrading sessions; missing marks; evidenced symbol identity changes; future feature reads; same-session execution rejection; metadata/session/duplicate quote validation; edited manual flags blocked; original evidence checksum tampering; immutable old results. Strict future action-notice vintage checks are also exercised.

Tests of transformations/official file parsing use clearly synthetic fixtures, not fabricated historical evidence. No strategy, HMM, exposed holdout or execution simulation ran. C++ Release checks execute existing test targets; no C++ source edits, parser changes or sanitizer-validation claim.
