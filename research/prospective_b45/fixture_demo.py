"""Reproducible SYNTHETIC clock-advanced engineering acceptance, not future evidence."""
from pathlib import Path
from .tests.test_prospective import seeded,Clock,outcomes
from .ledger import Ledger
from .service import ResearchService
from .evaluation import evaluation
from .operator import OUT
from research.nse_data_recovery.controls import json_new

def main():
    out=OUT/'dry-run-v1';out.mkdir(exist_ok=False)
    class Factory:
        def mktemp(self,name):return out
    path,now,spec,dates,series=seeded.__wrapped__(Factory())
    time=Clock(now);service=ResearchService(Ledger(path,test=True,now=time));features=service.features(spec,dates[160]);p=service.predict(dates[160]);time.tick()
    duplicate=service.predict(dates[160]);restarted=ResearchService(Ledger(path,test=True,now=time));assert restarted.predict(dates[160])==p==duplicate
    try:service.score(p['record_hash']);raise AssertionError('premature score accepted')
    except ValueError as e:pending=str(e)
    outcomes(service,time,spec,dates,series);score=service.score(p['record_hash']);assert service.score(p['record_hash'])==score
    json_new(out/'acceptance.json',dict(schema_version='B45_SYNTHETIC_ACCEPTANCE_V1',synthetic=True,clock_injected=True,genuine_predictions=0,genuine_outcomes=0,
        fixture_generator='research/prospective_b45/tests/test_prospective.py:seeded',feature_matrix=features['matrix'].tolist(),assets=features['assets'],prediction=p,score=score,
        premature_score_rejection=pending,restart_identical=True,idempotent=True,summary=evaluation(service.ledger),events=len(service.ledger.events())))
    print('PASS isolated DRY_RUN: source fixtures → frozen inference → commitment → restart/duplicate → premature rejection →20 simulated session outcomes → immutable score. Genuine evidence:0.')

if __name__=='__main__':main()
