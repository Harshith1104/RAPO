# A3.4.1 archive integrity report

There is no Git repository at the project root. `git status --short` returned
exit code 128; its exact diagnostic was recorded before existing-file edits.
A filesystem checkpoint was used instead of inventing a Git branch or commit.

The checkpoint inventories 361 relevant files: preserved Python source and
tests, research modules, existing output files, manifests/catalogues, root
reports, and non-build C++ source/fixtures/replay artifacts. ZIP source,
configuration, and report copies provide the versioned pre-repair checkpoint.

Checkpoint ZIP SHA-256:

`23bce05d29fe956fdd611808c9558417d7e5c49557aa21166c7810577a0b6706`

After the full Python and C++ checks, exactly two inventoried existing files
changed intentionally:

- `run_nse_a3_3.py`: routes reporting to the new read-only API and disables its
  automatic legacy-evaluation entry.
- `research/nse_alpha_lab/tests/test_stage0.py`: converts the four defect
  reproductions to ordinary passing version 2 regressions.

There are zero unexpected inventory changes. All 69 files in the earlier A3.3
integrity receipt separately match their saved SHA-256 values. No A3.3 frozen
configuration, NAV, returns, ledger, summary, diagnostic report, Phase 5/6
research output, or protected C++ artifact was replaced. Compiled build trees
and transient CTest logs are excluded from the source/research checkpoint.

Machine-readable evidence:

- `outputs/nse_a3_4_1/checkpoint/before.json`
- `outputs/nse_a3_4_1/checkpoint/legacy_code_checkpoint.zip`
- `outputs/nse_a3_4_1/checkpoint/original_failing_regressions.log`
- `outputs/nse_a3_4_1/validation_summary.json`

The receipt also stores repaired code hashes and the unchanged dataset-manifest
hash. The old A3.4 stop decision remains historical evidence; the current
versioned decision is recorded separately under A3.4.1.
