"""Finish the existing dual mission with exclusive, additive reports and seals.

Run only after focused_final.xml and focused_final_resumed.log are complete.
No test execution, model fit, network access, registration or runtime writer.
The original checkpoint is imported for independent read-only verification.
"""
import csv
import hashlib
import importlib.util
import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RANK = ROOT / 'outputs/b4_9_stabilization/v1'
AX2 = ROOT / 'outputs/rama_x_ax2/v1'
sys.path.insert(0, str(ROOT))


def read(path):
    return json.loads(Path(path).read_text())


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def canonical(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def save(path, value):
    with Path(path).open('x') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def markdown(path, value):
    with Path(path).open('x') as stream:
        stream.write(value.strip() + '\n')


def results(path):
    counts = Counter(passed=0, failed=0, errors=0, xfail=0, skipped=0)
    cases = []
    for case in ET.parse(path).iter('testcase'):
        skip = case.find('skipped')
        state = ('failed' if case.find('failure') is not None else
                 'errors' if case.find('error') is not None else
                 'xfail' if skip is not None and skip.get('type') == 'pytest.xfail' else
                 'skipped' if skip is not None else 'passed')
        counts[state] += 1
        cases.append(dict(id=case.get('classname') + '::' + case.get('name'), state=state))
    return dict(counts=dict(counts), cases=cases, sha256=digest(path))


def check_resume_artifacts():
    inventory = read(HERE / 'resume_inventory.json')['files']
    wrong = [name for name, info in inventory.items()
             if not (ROOT / name).is_file() or digest(ROOT / name) != info['sha256']]
    assert not wrong, wrong
    return dict(total=len(inventory), matched=len(inventory), mismatches=[],
                manifest='outputs/rama_dual_mission/v1/resume_inventory.json',
                existing_reports_logs_sources_and_caches_preserved=True)


def checkpoint():
    spec = importlib.util.spec_from_file_location('_DUAL_RESUME_CHECKPOINT', HERE / 'checkpoint.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.verify()


def seal(directory, extra=()):
    paths = [p for p in directory.rglob('*') if p.is_file() and '__pycache__' not in p.parts
             and p.name != 'completion_receipt.json']
    paths += list(extra)
    mapping = {str(p.relative_to(ROOT)): digest(p) for p in sorted(set(paths))}
    receipt = dict(schema_version='RAMA_DUAL_ADDITIVE_COMPLETION_SEAL_V1',
                   recorded_at=datetime.now(timezone.utc).isoformat(),
                   sha256=mapping, canonical_file_manifest_hash=canonical(mapping),
                   prior_evidence_overwritten=False, acceptance_or_activation=False,
                   scope='Artifact integrity and completed engineering/report work; not safety approval or scientific qualification')
    save(directory / 'completion_receipt.json', receipt)
    return dict(files=len(mapping), sha256=digest(directory / 'completion_receipt.json'))


def main():
    retained = check_resume_artifacts()
    preservation = checkpoint()
    focused = results(RANK / 'focused_final.xml')
    assert focused['counts'] == dict(passed=63, failed=0, errors=0, xfail=0, skipped=0), focused
    assert '63 passed' in (RANK / 'focused_final_resumed.log').read_text()
    suite = ET.parse(RANK / 'focused_final.xml').getroot().find('testsuite')
    started = datetime.fromisoformat(suite.get('timestamp'))
    rank_test_sources = ['tests/test_safety_stabilization.py', 'tests/test_adversarial_b496.py',
                         'tests/test_adversarial_b494.py', 'tests/test_safety_b495.py']
    assert all((ROOT / name).stat().st_mtime <= started.timestamp() for name in rank_test_sources)
    test_source_bindings = {name: digest(ROOT / name) for name in rank_test_sources}
    selection = read(HERE / 'resume_focused_completion_selection.json')
    assert len(selection['selected']) == 63 and not selection['deselected']
    exact_six = ['test_A1_late_history[prediction]', 'test_A1_late_history[outcome]',
                 'test_A2_mixed_action_gap[0]', 'test_A3_batch_invalidation',
                 'test_A4_intent_ack', 'test_A5_namespace_race']
    assert all(any(c['id'].endswith('::' + name) and c['state'] == 'passed'
                   for c in focused['cases']) for name in exact_six)
    initial = results(RANK / 'candidate6_before.xml')
    assert initial['counts']['failed'] == 6 and initial['counts']['passed'] == 1
    ax2 = results(AX2 / 'targeted_peer_verified.xml')
    assert ax2['counts'] == dict(passed=37, failed=0, errors=0, xfail=0, skipped=0)
    ax_manifest = read(AX2 / 'implementation_manifest.json')
    assert all(digest(ROOT / p) == h for p, h in ax_manifest['source_hashes'].items())
    from research.rama_x_ax2.report import validate as ax_validate
    spec, audit = ax_validate()
    assert spec['input_gate_passed'] is False
    ax_resume = read(AX2 / 'coordinator_resume_verification.json')
    assert ax_resume['market_fits'] == ax_resume['qualified_rows'] == ax_resume['qualified_symbols'] == 0

    from research.safety_stabilization import binding
    proposal = read(RANK / 'candidate_protocol_revision7.json')
    binding.validate(proposal, canonical(proposal))
    parent = read(binding.PARENT)
    assert all(proposal[k] == parent[k] for k in binding.SCIENCE)
    revision4 = read(ROOT / 'outputs/b4_9_1/v1/proposed_protocol_revision4.json')
    assert all(proposal[k] == revision4[k] for k in binding.SCIENCE)
    assert proposal['recorder'] == parent['recorder']
    config = read(RANK / 'candidate_recorder_OFF.json')
    assert config['mode'] == 'OFF' and config['paused'] is True
    assert all(config[k] is None for k in ['design_approval', 'passive_approval', 'first_signal', 'review_ack'])
    assert not any(proposal['safety_candidate'][k] for k in ['registered', 'approved', 'activation'])
    assert config['protocol_sha256'] == digest(RANK / 'candidate_protocol_revision7.json')
    assert config['protocol_hash'] == canonical(proposal)
    assert config['processing_hash'] == canonical(proposal['processing'])

    baseline = results(HERE / 'safe_baseline.xml')
    assert baseline['counts'] == dict(passed=1053, failed=16, errors=0, xfail=7, skipped=0)
    groups = dict(ordinary_preserved_candidate_failures=[], historical_baseline_failures=[],
                  isolation_harness_failures=[], expected_legacy_xfails=[])
    for case in baseline['cases']:
        if case['state'] == 'xfail':
            groups['expected_legacy_xfails'].append(case['id'])
        elif case['state'] == 'failed':
            if 'test_adversarial_b494' in case['id'] or 'test_adversarial_b496' in case['id']:
                groups['ordinary_preserved_candidate_failures'].append(case['id'])
            elif 'test_rama_x_ax1' in case['id']:
                groups['isolation_harness_failures'].append(case['id'])
            else:
                groups['historical_baseline_failures'].append(case['id'])
    assert [len(groups[k]) for k in groups] == [11, 4, 1, 7]
    baseline_selection = read(HERE / 'safe_baseline_selection.json')
    assert len(baseline_selection['deselected']) == 186
    archival = read(HERE / 'archival_failure_reconciliation.json')
    assert digest(ROOT / '.gitignore') == archival['current_gitignore_hash']
    assert digest(ROOT / 'paper_trading/runtime/b0.sqlite3') == archival['current_account_hash']
    historical = []
    for original in archival['four_runtime_assertions']:
        old = read(ROOT / original['baseline'])
        assert not any(Path(name).name.startswith('.env') for name in old['files'])
        wrong_files = [p for p, h in old['files'].items() if digest(ROOT / p) != h]
        wrong_runtime = [p for p, h in old['runtime'].items() if digest(ROOT / p) != h]
        assert not wrong_files and wrong_runtime == ['paper_trading/runtime/b0.sqlite3']
        historical.append(dict(baseline=original['baseline'], protected_matched=len(old['files']),
                               runtime_mismatch=wrong_runtime, unchanged_from_prior_reconciliation=True))
    reconciliation = dict(schema_version='RAMA_DUAL_FAILURE_RECONCILIATION_V1',
        baseline=baseline['counts'], baseline_deselected=186, categories=groups,
        category_counts={k: len(v) for k, v in groups.items()}, historical_checks=historical,
        ordinary_explanation='Five ordinary B494 failures target preserved candidate5; six ordinary B496 failures target preserved candidate6. They remain ordinary failures, never reclassified as xfail. Candidate7 replay passes separately.',
        historical_explanation='Four old before-manifests retain an earlier b0.sqlite3 account hash. The prior reconciliation records the user-confirmed app run. The current mission baseline matches exactly; no account rollback or baseline rebase was performed.',
        isolation_explanation='One AX1 test expects FileExistsError from exclusive create of an occupied protected file; the coordinator write fuse rejects first with PermissionError. This remains a disclosed harness conflict, not a product failure, a passing result, or permission to weaken the fuse.',
        archival_gitignore=dict(old=archival['old_gitignore_hash'], current=archival['current_gitignore_hash'],
                              status='Previously recorded pre-B0 mismatch; unchanged in this mission'),
        expected_legacy_explanation='Seven pre-existing B493 legacy xfails remain separate from ordinary failures.',
        incomplete_runs=[dict(path='outputs/rama_dual_mission/v1/safe_full.xml', reason='Zero test cases: collection/interruption artifact, not a passing suite'),
                         dict(path='outputs/b4_9_stabilization/v1/focused_final.log', reason='Interrupted during resumption with 15 progress dots; no completed XML or exit result; superseded by completed focused_final_resumed.log and focused_final.xml')],
        broad_suite_rerun=False, broad_suite_reason='Completed 1076-case baseline is present. Existing source/tests remain byte-identical; the added candidate has a separately completed focused regression suite.',
        cpp=dict(passed=5, failed=0, retained_completed_result=True, log='cpp_release.log'),
        intermediate_rank_runs_retained=True, pooled_test_totals=False,
        new_candidate_ordinary_failures=0)
    save(HERE / 'failure_reconciliation_final.json', reconciliation)

    with (AX2 / 'pilot_gap_manifest.csv').open(newline='') as stream:
        gaps = list(csv.DictReader(stream))
    assert len(gaps) == 128
    recovered = [r for r in gaps if r['archive_content_recovered'] == 'True']
    missing = [r for r in gaps if r['archive_content_recovered'] == 'False']
    assert len(recovered) == 12 and len(missing) == 116
    assert set(r['symbol'] for r in gaps) == set(spec['pilot'])
    assert len(set((r['symbol'], r['session']) for r in gaps)) == 128
    unmet = ['Historical source availability/version or revision binding',
             'Exact-session identity and price/volume unit compatibility',
             'Supported completion and defined action scope']
    manifest = dict(schema_version='AX2_ACQUISITION_ACCOUNTING_ADDENDUM_V1',
        basis_sha256={name: digest(AX2 / name) for name in ['minimal_acquisition_manifest.json', 'pilot_gap_manifest.csv', 'recovered_content_ONLY.parquet', 'experiment_specification.json']},
        pilot=spec['pilot'], total_original_gap_requests=128, locally_recovered_content=12,
        remaining_missing_payloads=116, historical_qualified_rows=0,
        recovered_content=[dict(symbol=r['symbol'], session=r['session'], source_sha256=r['recovered_source_sha256'],
                                historical_availability_supported=False, outstanding_evidence=unmet) for r in recovered],
        missing_content=[dict(symbol=r['symbol'], session=r['session'], expected_archive=r['expected_archive'],
                              required_fields=r['missing_fields'], outstanding_evidence=unmet) for r in missing],
        source_observation_times='Actual retained 2026 timestamps; never backdated to 2017–2023',
        accepted_availability='Actual historical observation OR documented conservative upper bound supported by historical source version and revision evidence',
        gate='BLOCKED_BY_EXACT_DATA_REQUIREMENTS', B2_trained=False, V1_trained=False,
        new_downloads=0, research_specification_unchanged=True)
    save(AX2 / 'acquisition_accounting_addendum.json', manifest)

    coordinator = dict(schema_version='RAMA_DUAL_COORDINATOR_VALIDATION_V1',
        baseline=baseline['counts'], baseline_deselected=186,
        failure_categories=reconciliation['category_counts'],
        failure_detail='outputs/rama_dual_mission/v1/failure_reconciliation_final.json',
        cpp_passed=5, cpp_failed=0,
        rank_focused=focused['counts'], exact_original_six=dict(passed=6, failed=0, tests=exact_six),
        rank_completed_log='outputs/b4_9_stabilization/v1/focused_final_resumed.log',
        rank_completed_xml='outputs/b4_9_stabilization/v1/focused_final.xml',
        rank_test_source_hashes=test_source_bindings,
        test_source_mtimes_precede_completed_run=True,
        scientific_sections_equal_to_revisions=[4, 6],
        ax2_focused=ax2['counts'], ax2_focused_retained_without_rerun=True,
        preservation=preservation, resumed_artifact_preservation=retained,
        no_large_suite_rerun=True, independent_safety_acceptance=False,
        candidate7_registered=False, candidate7_approved=False, candidate7_active=False)
    save(RANK / 'coordinator_validation.json', coordinator)
    from research.safety_stabilization.report import publish
    publish()

    markdown(RANK / 'RESUMPTION_COMPLETION_ADDENDUM.md', f'''
# RAMA-Rank engineering completion from the interrupted state

Candidate7 engineering verification is complete: **63 passed, 0 failed, 0 errors,
0 xfail, 0 skipped**. The six original B4.9.6 counterexamples pass unchanged
through the new candidate. The cache interleaving, prediction-only source changes,
missing nested source, unavailable current view and pending-to-censored deadline
cases pass. Calendar, cap, terminal freeze, immutable prefix, dependency pins,
lost acknowledgements and thread/process initialization remain covered.

No repair source or existing test was edited during resumption. The two failures
in attempt4 came from a test process that overlapped the preceding test-file edit;
the saved current tests passed in the two-case probe and the completed full focused
run. Attempt3's censor transition failure and all other earlier failures remain
in their original logs. The first resumed full run was interrupted and remains
incomplete; use **focused_final_resumed.log** with **focused_final.xml** for the
completed result. The file named focused_final.log is an incomplete log.

Protocol hash: `{canonical(proposal)}`.
Processing hash: `{canonical(proposal['processing'])}`.
The new hash-bound proposal and OFF configuration were absent at restart and
were written exclusively after inspection. Their local timestamp is not evidence
of production registration. Frozen science and recorder definitions match revision6.
All code/data/library pins validate. Registered, approved and activated remain false;
the inherited non-QA write guard continues to reject this unregistered candidate.

Engineering completion does not grant independent safety acceptance. That review,
any subsequent exact binding registration and distinct approvals remain outstanding.
No new phase was started. Real power-loss durability and privileged compromise
remain outside the tested scope.
''')
    markdown(HERE / 'REGRESSION_AND_PRESERVATION_FINAL.md', f'''
# Completed regression evidence and preservation

The completed broad baseline is **1,053 passed, 16 ordinary failures, 7 expected
legacy xfails, 186 deselected**. Its 16 failures comprise **11 preserved older
candidate counterexamples**, **4 historical account-baseline mismatches**, and
**1 write-fuse/exception-type conflict**. None was edited, xfailed, suppressed or
reported as a pass. The seven legacy xfails are a separate category. The historical
pre-B0 .gitignore discrepancy also remains disclosed in the original reconciliation.
The mission baseline was neither rebased nor restored to those historical hashes.

The separately completed final candidate suite is **63/63 passed**. AX2 retains
its **37/37 passed** result with unchanged implementation hashes. The existing
isolated C++ release run retains **5/5 passed**. These scopes overlap earlier
work and must not be added into an invented unique total. The zero-case
safe_full.xml and the first interrupted focused_final.log are incomplete results.
No large suite was repeated: its completed baseline was already available.

Independent final checks match **5,610/5,610 protected files** and **130/130 runtime
files**, including the exact runtime file set. Every pre-resumption mission file
also matches its captured hash. Prior B491/B492/B493/B494/B495/B496/AX1 seals match.
Controls, approval references, frozen model bytes and environment-file metadata
match; secret contents were not read or hashed. The genuine ledger hash chain has
**47 events, 0 predictions and 0 outcomes**, head
`{preservation['ledger']['head']}`. Recorder mode is **OFF**, with existing
configs paused and approval/start references null. Candidate7 has the same OFF
posture and has not been registered, approved or activated.

Tests use independent scratch stores. The reviewed safe_suite.py adds protected
file/runtime write rejection and disables test network connections; subprocess
QA tests additionally enforce their own scratch-only Ledger.connect boundary.
No application/account/order suite was launched. Full machine-readable categories,
case IDs and limitations are in failure_reconciliation_final.json. Passing focused
engineering tests are neither genuine prospective evidence nor a scientific result.
''')
    markdown(AX2 / 'AX2_RESUMPTION_FINAL.md', '''
# AX2 scientific completion from the interrupted state

**Scientific verdict: BLOCKED BY EXACT DATA REQUIREMENTS.** The existing **37
focused tests pass**, and their source hashes, environment versions and frozen
specification/registry bindings match. They were retained without a redundant rerun.
Exact predefined 16-stock membership/order and correction-date rejection and
monotonicity safeguards remain in that tested source.

The 128 exact pilot gaps comprise **12 recovered content rows** (INFY and
ICICIBANK, six dates each) and **116 missing payload rows**. All 16 rows remain
missing on each of 2017-10-19 and 2018-11-07; on each of the other six dates,
2 rows have recovered content and 14 remain missing. The new acquisition accounting
addendum enumerates every recovered and missing symbol/date separately and binds
the original request manifest. No earlier manifest, dataset or evidence file changed.

Recovered rows retain their actual 2026 observation times. They do not prove that
the historical bytes were available before the 2017–2023 decisions. Qualified
symbols: **0/16**; qualified historical rows: **0**; B2/V1 market fits: **0/0**;
OOS decisions: **0**. Incremental IC, uncertainty and net-cost results remain
unavailable. Synthetic fixture fits are engineering tests only.

The outstanding gate is evidence of historical source availability/version or
revision bounds plus price/volume units, identity, completion and action scope
over an adequate predefined training/evaluation interval. An independently
supported conservative availability bound can qualify; backdating a later fetch
cannot. Exact gap contents alone do not pass every essential gate. No training,
model search, prospective recording or new phase was launched. The shared final
preservation receipt verifies the unchanged 5,610 protected files, 130 runtime
files, 47-event ledger/head, approval references and OFF state.
''')

    # Verify again after all report writers, before binding new completion seals.
    final_preservation = checkpoint()
    save(HERE / 'preservation_final.json', final_preservation)
    final_retained = check_resume_artifacts()
    save(HERE / 'resumed_artifact_preservation_final.json', final_retained)
    rank_seal = seal(RANK, list((ROOT / 'research/safety_stabilization').glob('*.py')) + [ROOT / 'tests/test_safety_stabilization.py'])
    ax_seal = seal(AX2, list((ROOT / 'research/rama_x_ax2').glob('*.py')) + [ROOT / 'tests/test_rama_x_ax2.py'])
    summary = dict(schema_version='RAMA_DUAL_MISSION_FINAL_VERDICTS_V1',
        rank=dict(engineering='FIXED_WITHIN_TESTED_SCOPE', independent_acceptance='PENDING',
                  tests=focused['counts'], original_counterexamples_passed=6,
                  registration=False, approval=False, active=False, seal=rank_seal),
        ax2=dict(science='BLOCKED_BY_EXACT_DATA_REQUIREMENTS', tests=ax2['counts'],
                 pilot=spec['pilot'], qualified_symbols=0, qualified_rows=0,
                 recovered_content_rows=12, missing_payload_rows=116,
                 B2_market_fits=0, V1_market_fits=0, out_of_sample_decisions=0, seal=ax_seal),
        broader_regression=baseline['counts'], baseline_deselected=186,
        regression_failure_categories=reconciliation['category_counts'], cpp_passed=5,
        preserved=dict(protected=final_preservation['protected'], runtime=final_preservation['runtime'],
                       ledger=final_preservation['ledger'], approvals_unchanged=True,
                       runtime_file_set_unchanged=True, prior_seals_unchanged=True,
                       recorder='OFF', original_artifacts=final_retained),
        no_new_phase=True, no_gate_weakened=True, no_existing_evidence_overwritten=True)
    save(HERE / 'final_verdicts.json', summary)
    shared_seal = seal(HERE, [RANK / 'completion_receipt.json', AX2 / 'completion_receipt.json'])
    # Read back every new seal. A seal never claims to hash itself.
    for directory in [RANK, AX2, HERE]:
        receipt = read(directory / 'completion_receipt.json')
        assert all(digest(ROOT / p) == h for p, h in receipt['sha256'].items())
    print(json.dumps(dict(rank=summary['rank'], ax2=summary['ax2'], shared_seal=shared_seal,
                          ledger=final_preservation['ledger']), indent=2))


if __name__ == '__main__':
    main()
