# B4.9.6 — Actual adversarial executions

| Run | Passed | Failed | Expected failures | Ordinary skips |
| --- | ---: | ---: | ---: | ---: |
| Preserved candidate 5 original residuals | 0 | 5 | 0 | 0 |
| Initial attempt 1, including routing error | 31 | 6 | 0 | 0 |
| Attempt 2, including spontaneous race | 35 | 6 | 0 | 0 |
| Preliminary suite before added replay control | 36 | 6 | 0 | 0 |
| Preliminary full before added replay control | 1184 | 16 | 7 | 0 |
| Final independent candidate 6 suite | 37 | 6 | 0 | 0 |
| Original replays + positive control + stopping-prefix probe | 7 | 0 | 0 | 0 |
| Counterexample repeat including positive contrast | 1 | 6 | 0 | 0 |
| Isolated deterministic namespace race | 0 | 1 | 0 | 0 |
| Existing candidate 6+candidate 5 author regression | 115 | 0 | 7 | 0 |
| Legacy markers disabled | 0 | 7 | 0 | 0 |
| Complete repository Python | 1185 | 16 | 7 | 0 |
| C++ Release | 5 | 0 | 0 | 0 |

These runs are separate evidence, not pooled unique pass counts. All six final failures repeated in fresh temporary fixtures. They are ordinary unmarked assertions, not expected-failure annotations. Full traces and witnesses are retained. Candidate 6 routing is proven by the concrete class module, prediction revision 6 and processing bindings; old 56 tests were also source-reviewed and rerun in the 115-test author group.

Harness transparency: first attempt had 31 passes/6 failures, including an F06 replay restart incorrectly using candidate 5. Only the new audit alias was corrected to candidate 6; the original assertion and old file were untouched. Second attempt had 35 passes/6 failures: the five planned new counterexamples plus a spontaneously observed namespace initialization race. A preliminary 42-case suite added a deterministic race probe and had 36 passes/6 failures; the ordinary concurrent probe happened to pass there. Earlier traces remain, including the race; no claim that its spontaneous schedule is deterministic.

Before sealing, the auditor noticed that the original replay endpoint helper still used its old price formula while the new starting fixture used the independent formula. This could trivially satisfy some original rejection assertions through unrelated raw-price invalidation. The new alias now routes its source helper to the same independent generator, and an additional positive control proves 40 accepted labels with VERIFIED_NO_RELEVANT_CHANGE and no earlier invalidation before the original adversaries. All five exact original assertions pass after that correction. The final 43-case suite and complete repository regression were rerun. Earlier unsealed reporting drafts are retained under `drafts/prior_harness_review/`and explicitly NOT_FINAL; no prior-phase sealed report was rewritten. The six novel counterexamples use consistent audit-owned helpers throughout and were repeated again after alignment.

Reproduce with new destinations, never overwrite this occupied version:
```sh
.venv/bin/python -m pytest -q tests/test_adversarial_b496.py -o junit_family=xunit1
.venv/bin/python -m pytest -q tests/test_safety_b495.py tests/test_safety_b493.py tests/test_safety_b493_legacy.py
.venv/bin/python -m pytest --runxfail -q tests/test_safety_b493_legacy.py
.venv/bin/python -m pytest -q
ctest --test-dir hft_engine/build-release --output-on-failure
```
The first, third and full commands deliberately expose defects and are not green acceptance commands. No production fix is authorized or performed here. Frontend/browser checks were not rerun because no UI/API/engine implementation changed; C++preservation checks did execute.
