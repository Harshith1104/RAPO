# B4.9.6 — Actual adversarial executions

| Run | Passed | Failed | Expected failures | Ordinary skips |
| --- | ---: | ---: | ---: | ---: |
| Preserved candidate 5 original residuals | 0 | 5 | 0 | 0 |
| Final independent candidate 6 suite | 36 | 6 | 0 | 0 |
| Counterexample repeat including positive contrast | 1 | 6 | 0 | 0 |
| Isolated deterministic namespace race | 0 | 1 | 0 | 0 |
| Existing candidate 6+candidate 5 author regression | 115 | 0 | 7 | 0 |
| Legacy markers disabled | 0 | 7 | 0 | 0 |
| Complete repository Python | 1184 | 16 | 7 | 0 |
| C++ Release | 5 | 0 | 0 | 0 |

These runs are separate evidence, not pooled unique pass counts. All six final failures repeated in fresh temporary fixtures. They are ordinary unmarked assertions, not expected-failure annotations. Full traces and witnesses are retained. Candidate 6 routing is proven by the concrete class module, prediction revision 6 and processing bindings;old 56 tests were also source-reviewed and rerun in the 115-test author group.

Harness transparency: first attempt had 31 passes/6 failures,including an F06 replay restart incorrectly using candidate 5. Only the new audit alias was corrected to candidate 6;the original assertion and old file were untouched. Second attempt had 35 passes/6 failures: the five planned new counterexamples plus a spontaneously observed namespace initialization race. The final suite adds a deterministic race probe and has 36 passes/6 failures;the ordinary concurrent probe happened to pass there. Earlier traces remain, including the race;no claim that its spontaneous schedule is deterministic. The final barrier-controlled race reproduced separately and in the counterexample repeat.

Reproduce with new destinations,never overwrite this occupied version:
```sh
.venv/bin/python -m pytest -q tests/test_adversarial_b496.py -o junit_family=xunit1
.venv/bin/python -m pytest -q tests/test_safety_b495.py tests/test_safety_b493.py tests/test_safety_b493_legacy.py
.venv/bin/python -m pytest --runxfail -q tests/test_safety_b493_legacy.py
.venv/bin/python -m pytest -q
ctest --test-dir hft_engine/build-release --output-on-failure
```
The first,third and full commands deliberately expose defects and are not green acceptance commands. No production fix is authorized or performed here. Frontend/browser checks were not rerun because no UI/API/engine implementation changed;C++preservation checks did execute.
