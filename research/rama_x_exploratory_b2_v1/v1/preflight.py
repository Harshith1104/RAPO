"""Final integrity gate before the first retrospective historical fit."""
import xml.etree.ElementTree as ET
from study import *


def main():
    c=config();manifest=read(OUT/'qualified_dataset_manifest.json')
    check(manifest['primary_coverage_gate']['passed'],'COVERAGE_GATE')
    check(digest(OUT/'analytical_observations.parquet')==manifest['dataset_sha256'],'DATASET_CHANGED')
    baseline=read(OUT/'preservation_baseline.json')
    wrong=[p for p,h in baseline['sha256'].items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h]
    check(not wrong,'PROTECTED_ARTIFACT_CHANGED')
    state=import_recovery().preservation()
    cases=list(ET.parse(OUT/'validation.xml').iter('testcase'))
    failures=[p.get('name') for p in cases if p.find('failure') is not None or p.find('error') is not None]
    check(len(cases)==37 and not failures,'TEST_GATE')
    save(OUT/'test_receipt.json',dict(recorded_at_utc=now(),passed=len(cases),failed=len(failures),failures=failures,
        validation_sha256=digest(OUT/'validation.xml'),copied_recovery_tests_rerun=15,new_study_cases=22,
        engineering_fits='Four model fits on generated synthetic return/quantity fixtures only. No historical rows used in fit tests.',
        prior_54_tests_retained=True,read_only_recovery_test_adapter='Only copied test module DATA variable adapted to intact v1/raw in this repo',
        command='PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_x_exploratory_b2_v1/v1/test_study.py --basetemp=/tmp/rama_x_exploratory_b2_v1_v1 --junitxml=outputs/rama_x_exploratory_b2_v1/v1/validation.xml'))
    sources={str(p.relative_to(ROOT)):digest(p) for p in Path(__file__).parent.glob('*.py')}
    save(OUT/'implementation_freeze_receipt.json',dict(frozen_at_utc=now(),sha256=sources,
        protocol_identity=canonical(c),test_receipt_sha256=digest(OUT/'test_receipt.json'),
        historical_model_fits_so_far=0,evaluation_metrics_computed_so_far=False,
        scope='Execution/feature/label/test code bound before first historical model construction'))
    save(OUT/'before_fit_receipt.json',dict(checked_at_utc=now(),passed=True,protected_files=len(baseline['sha256']),
        source_hashes_verified=len(c['input_sha256']),current_nse_archive_hashes_verified=8,
        dataset_sha256=manifest['dataset_sha256'],protocol_identity=canonical(c),strict_AX2_authorized=False,
        exploratory_offline_fitting_authorized=True,ledger=state['ledger'],recorder='OFF',approval=False))
    print(json.dumps(dict(passed=True,engineering_tests=len(cases),protected_unchanged=len(baseline['sha256']),historical_fits=0),indent=2))


if __name__=='__main__':main()
