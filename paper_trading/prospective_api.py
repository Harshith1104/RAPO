"""Read-only B4.5 composition. GETs never create a ledger or call providers."""
from pathlib import Path
from fastapi import HTTPException,Query
from .rama_rank_api import create_app as existing_app
from research.prospective_b45.ledger import Ledger
from research.prospective_b45.operator import DB
from research.prospective_b45.service import ResearchService
from research.prospective_b45.readiness import readiness
from research.prospective_b45.evaluation import evaluation

def create_app(*args,research_db=DB,**kwargs):
    app=existing_app(*args,**kwargs)
    def store():
        try:return Ledger.readonly(Path(research_db))
        except (OSError,ValueError,__import__('sqlite3').DatabaseError):raise HTTPException(503,'Research ledger unavailable or integrity check failed') from None
    @app.get('/api/v1/research/prospective/status')
    def status():
        s=store();result=ResearchService(s).status();r=readiness(s)
        result['model_input_eligibility']='QUALIFIED FOR FROZEN RESEARCH INFERENCE' if r['eligible_cross_section'] else 'BLOCKED'
        return result|dict(readiness=r,evaluation=evaluation(s))
    @app.get('/api/v1/research/prospective/events')
    def events(after:int=Query(0,ge=0),limit:int=Query(20,ge=1,le=100)):
        rows=[e for e in store().events() if e['seq']>after];page=rows[:limit]
        # Raw provider payloads/model coefficients are not a public API.
        public=[]
        for e in page:
            p=e['payload'];public.append(dict(seq=e['seq'],kind=e['kind'],created_at=e['created_at'],hash=e['record_hash'],
                session=p.get('session_date',p.get('signal_session')),symbol=p.get('symbol'),status=p.get('completion_status',p.get('mode',p.get('reason'))),
                metrics=p.get('metrics') if e['kind']=='SCORE' else None,synthetic=p.get('synthetic',False)))
        return dict(events=public,next_after=page[-1]['seq'] if len(rows)>len(page) and page else None)
    return app
