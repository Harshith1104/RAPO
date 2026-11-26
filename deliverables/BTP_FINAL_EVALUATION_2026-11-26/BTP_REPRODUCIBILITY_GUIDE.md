# Reproducibility guide

Work from the original repository checkout with Python 3.14 in `.venv`, Node v26.10, npm, CMake and Firefox. The folder is an evaluation release built on this workspace's pinned research outputs. Source manifests may bind original absolute paths. The assessment PDFs are independently readable.

## Validation commands

Run from the repository root. The staged production site is included in the release.

```bash
bundle="deliverables/BTP_FINAL_EVALUATION_2026-11-26"
./"$bundle"/START_DRISHTIQ.sh
```

From a second terminal, `curl --noproxy '*' -fsS http://127.0.0.1:8000/api/demo/health` checks the running instance. Stop it with Ctrl+C. The existing `START_BTP_QUANTLAB.sh` path starts the same app.

The build copies the pinned frontend into a temporary tree, applies the historical-mode and DRISHTIQ changes, and runs the normal test, TypeScript and Vite pipeline. Use a separate build target to preserve the submitted assets.

```bash
build_dir="$(mktemp -d /tmp/drishtiq-web.XXXXXX)"
BTP_EVALUATION_WEB_OUT="$build_dir" ./"$bundle"/BUILD_BTP_QUANTLAB.sh --test
native_dir="$(mktemp -d /tmp/drishtiq-cpp.XXXXXX)"
cmake -S hft_engine -B "$native_dir" -DCMAKE_BUILD_TYPE=Release
cmake --build "$native_dir" --parallel 4
ctest --test-dir "$native_dir" --output-on-failure
```

The Python and Firefox runners write evidence into the bundle. Re-run them in an isolated copy with the pinned workspace inputs so the submitted evidence stays intact. The technical verification lists commands, selected nodes and exits. The browser uses Firefox BiDi and the loopback app with a clean profile, and exercises one preview-only POST.

## Selected research and state checks

- Frozen Ridge file SHA-256 is `e4e785284479ef8774b148ab28450286f63fe098a9bbc35e3af38fddb2b8adc1`. It is distinct from the fold models in the B4.3 summary. The registered protocol and data/processing hashes remain tied to their original approvals.
- Genuine ledger SHA chain head is `4541d37982d2e8771160c277fb43f3300015a61abc8b7d57d3533b226090774b` over 47 events. Recorder OFF and zero genuine prediction/outcome events.
- For the B4.3 numeric evidence read `outputs/b4_3/v2/ranking_summary.json`. The separate B4.4 file reports its HAC computation and paired comparisons. Both are historical.
- S2/S1 use an identical 15-stock covariance snapshot. Recovered special-session observations are in a separate 27,728-row AX2 fact panel. The frozen AX2 experiment specification SHA-256 is `6ae0a1266ca06d0355424934bdc2cc6d9f4647323ff0bef8417a6fcbc89b449c`.
- The report and deck can be regenerated with `evidence/make_academic_outputs.py` using python-docx, python-pptx and Pillow. PDF conversion used LibreOffice headless. The report Markdown and speaker notes are the authoring inputs. Edit the supplied metadata fields in the sources or editable files and re-export after entry.

See `evidence/TECHNICAL_VERIFICATION.md` for exact runs, failures and exceptions. The evidence register binds essential source files to SHA-256.
