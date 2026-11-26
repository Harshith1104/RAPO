"""B4.6 read-only view over immutable, hash-bound audit projections."""
import json
from pathlib import Path
from fastapi import HTTPException
from .prospective_api import create_app as existing_app
from .b3_config import ROOT
from research.nse_data_recovery.controls import digest
DIRECTORY=ROOT/'outputs/b4_6/v2'
def evidence(directory=DIRECTORY):
    directory=Path(directory)
    try:
        manifest=json.loads((directory/'qualified_manifest.json').read_text())
        if manifest.get('schema_version')!='B46_MANIFEST_V2' or manifest.get('file')!='qualified_evidence.json':raise ValueError('manifest schema')
        path=directory/manifest['file']
        if path.stat().st_size>2_000_000 or digest(path)!=manifest['sha256']:raise ValueError('projection changed')
        result=json.loads(path.read_text())
        if result.get('schema_version')!='B46_PUBLIC_V2' or result['recorder']!='OFF' or result['genuine_predictions']!=0 or result['genuine_outcomes']!=0 or result['pnl'] is not None or result['preview']['status']!='ABSTAIN':raise ValueError('unsupported promotion')
        for p,h in result['source_hashes'].items():
            target=(ROOT/p).resolve()
            if not target.is_relative_to(ROOT) or digest(target)!=h:raise ValueError('source changed')
        frozen=json.loads((directory/'model_hashes.json').read_text())
        for p,h in frozen['processing'].items():
            target=Path(p).resolve()
            if not target.is_relative_to(ROOT) or digest(target)!=h:raise ValueError('frozen processing changed')
        if digest(ROOT/'outputs/b4_3/v2/models/ridge_2023.json')!=frozen['original_model_sha256']:raise ValueError('saved model changed')
        return result
    except (OSError,ValueError,KeyError,TypeError):raise HTTPException(503,'B4.6 evidence unavailable or hash/capability verification failed') from None
def create_app(*args,coverage_directory=DIRECTORY,**kwargs):
    app=existing_app(*args,**kwargs)
    @app.get('/api/v1/research/coverage')
    def coverage():return evidence(coverage_directory)
    return app
