"""B4.8 read-only evidence; all old APIs/ledgers remain unchanged."""
import json
from pathlib import Path
from fastapi import HTTPException
from .dividend_api import create_app as existing_app
from .b3_config import ROOT
from research.nse_data_recovery.controls import digest
from research.qualification_b48.prepare import OUT
from research.qualification_b48.core import PROCESSING

def evidence(directory=OUT):
    directory=Path(directory)
    try:
        m=json.loads((directory/'public_manifest.json').read_text())
        if m.get('schema_version')!='B48_MANIFEST_V1' or m.get('file')!='public_evidence.json':raise ValueError('schema')
        p=directory/m['file']
        if p.stat().st_size>3_000_000 or digest(p)!=m['sha256']:raise ValueError('projection')
        d=json.loads(p.read_text())
        if d['schema_version']!='B48_PUBLIC_V1' or d['processing_version']!=PROCESSING or d['recorder']!='OFF' or d['genuine_predictions'] or d['genuine_outcomes'] or d['pnl'] is not None or d['counts']['fully_qualified'] or d['preview']['status']!='ABSTAIN' or d['preview']['scores'] is not None or len(d['rows'])!=40 or any(r['data_qualified'] or r['final_eligible'] for r in d['rows']):raise ValueError('capability')
        for path,h in d['source_hashes'].items():
            target=(ROOT/path).resolve()
            if not target.is_relative_to(ROOT) or digest(target)!=h:raise ValueError('source/model changed')
        return d
    except (OSError,ValueError,TypeError,KeyError):raise HTTPException(503,'B4.8 evidence unavailable or source/model/capability verification failed') from None

def create_app(*args,qualification_directory=OUT,**kwargs):
    app=existing_app(*args,**kwargs)
    @app.get('/api/v1/research/qualification')
    def qualification():return evidence(qualification_directory)
    return app
