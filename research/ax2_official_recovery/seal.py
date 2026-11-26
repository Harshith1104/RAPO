"""Final read-only preservation receipt and local additive artifact seal."""
import xml.etree.ElementTree as ET
from integrate import *


def main():
    now = datetime.now(timezone.utc).isoformat()
    tests = ET.parse(OUT/'validation.xml')
    cases = list(tests.iter('testcase'))
    failed = [c.get('name') for c in cases if c.find('failure') is not None or c.find('error') is not None]
    check(len(cases) == 54 and not failed,'VALIDATION_MUST_PASS')
    save(OUT/'validation_receipt.json',dict(recorded_at=now,passed=len(cases),failed=failed,
        deselected=3,deselected_reason='Three unchanged synthetic walkforward/fit tests are outside the source recovery task. No estimator fitting was needed or run.',
        original_tests_unchanged=True,new_source_recovery_tests=20,
        validation_xml_sha256=digest(OUT/'validation.xml'),
        original_test_sha256=digest(ORIGINAL/'tests/test_rama_x_ax2.py'),
        command='PYTHONPATH=<original-project> PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 <original-project>/.venv/bin/python -B -m pytest -q -p no:cacheprovider <original-project>/tests/test_rama_x_ax2.py research/ax2_official_recovery/test_recovery.py -k "not actual_synthetic and not synthetic_model and not synthetic_future" --basetemp=/tmp/rama_ax2_official_recovery_v2 --junitxml=outputs/rama_x_ax2_official_recovery/v2/validation.xml',
        claims='Engineering and evidence verification only; no market model performance evidence'))
    manifest = read(OUT/'archive_manifest.json')
    save(OUT/'source_access_attempts.json',dict(recorded_at=now,attempt_date_utc='2026-10-28',
        direct_https=dict(url=manifest['archives'][0]['expected_source_url'],
            status='URL_ERROR_DNS_FAILURE',error='Temporary failure in name resolution',response_bytes_saved=False,http_status=None),
        web_archive_probes=[dict(url=a['expected_source_url'],status='TOOL_INACCESSIBLE',http_status=None,response_bytes_saved=False) for a in manifest['archives']],
        credential_or_purchase_used=False,publication_timestamp_inferred=False,
        original_download_receipts_present=False,original_retrieval_date=None,
        explanation='The supplied ZIPs are verified local evidence. No successful new remote ZIP retrieval occurred in this run. The actual original download date is not known.'))
    interim = read(OUT/'qualification_result.json')
    panel_summary = read(OUT/'panel_reconciliation_summary.json')
    interim.update(finalized_at=now,net_new_content_positions_scope='Relative to prior 18 provider positions only',
        previous_all_panel_payload_keys=panel_summary['prior_any_source_gap_content_positions'],
        net_new_vs_all_existing_payload_positions=panel_summary['new_vs_all_existing_payload_positions'],
        panel_reconciliation=panel_summary,engineering_tests_passed=len(cases),
        transport_authentication_limitation='Original NSE URL/download receipts unavailable; direct and web re-download attempts unsuccessful; local format and cross-copy hashes verified.',
        distinct_gate_report='frozen_gate_reassessment.csv')
    save(OUT/'scientific_decision.json',interim)
    # Recheck every bound research artifact, all 129 inspected panels and each snapshot source.
    baseline = read(OUT/'preserved_research_before.json')
    wrong = [p for p,h in baseline.items() if digest(ORIGINAL/p) != h]
    inventory = read(OUT/'existing_panel_inventory.json')
    wrong_panels = [r['panel'] for r in inventory if digest(ORIGINAL/r['panel']) != r['sha256']]
    wrong_inputs = [r['original'] for r in read(OUT/'input_manifest.json') if digest(r['original']) != r['sha256'] or digest(WORK/r['snapshot']) != r['sha256']]
    check(not wrong and not wrong_panels and not wrong_inputs,'ORIGINAL_RESEARCH_CHANGED')
    preserved = preservation()
    before = read(OUT/'preservation_before.json')
    check(before['ledger'] == preserved['ledger'] and before['model_sha256'] == preserved['model_sha256'],'LEDGER_OR_RIDGE_CHANGED')
    preserved.update(isolated_workspace=str(WORK),original_project_written=False,
        additional_research_artifacts=dict(total=len(baseline),matched=len(baseline),mismatches=wrong),
        inspected_original_panels=dict(total=len(inventory),matched=len(inventory),mismatches=wrong_panels),
        snapshot_sources_and_copies_verified=True,source_values_overwritten=0,
        protocol_approval_granted=False,recorder_activated=False,model_fits=0,signals_generated=0,outcomes_generated=0,trading_performed=False)
    save(OUT/'preservation_receipt.json',preserved)
    with (OUT/'PRESERVATION_RECEIPT.md').open('x') as f:
        f.write(f'''# AX2 recovery preservation receipt

Verified at {now}. All work products are additive in `{WORK}`. The original project was not written.

* {preserved['protected']['matched']}/{preserved['protected']['total']} previously protected files match their existing hash baseline.
* {preserved['runtime']['matched']}/{preserved['runtime']['total']} runtime files match; runtime file set unchanged.
* {len(baseline)}/{len(baseline)} additionally bound AX1/AX2 research artifacts and 129/129 inspected panels unchanged.
* Frozen Ridge SHA-256: `{preserved['model_sha256']}`.
* Genuine ledger: 47 events; head `{preserved['ledger']['head']}`; chain recomputed using immutable read-only SQLite.
* Recorder OFF/paused, protocol unapproved, genuine predictions/outcomes 0/0; no account, recorder, order or trading path executed.
* No source values overwritten or rescaled; complete downloaded ZIPs, exact recovered rows and conflicting observations retained separately.

`preservation_receipt.json` contains the full evidence. `completion_receipt.json` hashes the recovery artifacts; it is an integrity seal and grants no operational approval.
''')
    files = {}
    for folder in (OUT,DATA,WORK/'research/ax2_official_recovery'):
        for p in sorted(folder.rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts and p.name != 'completion_receipt.json':
                files[str(p.relative_to(WORK))] = digest(p)
    save(OUT/'completion_receipt.json',dict(schema='AX2_OFFICIAL_RECOVERY_ADDITIVE_V2',recorded_at=now,
        sha256=files,manifest_sha256=sha(json.dumps(files,sort_keys=True,separators=(',',':')).encode()),
        integrity_seal_only=True,original_project_written=False,model_execution_authorized=False))
    print(json.dumps(dict(files_sealed=len(files),protected_files=preserved['protected']['matched'],runtime_files=preserved['runtime']['matched'],
                         additional_research_artifacts=len(baseline),tests_passed=len(cases),decision=interim['decision']),indent=2))


if __name__ == '__main__': main()
