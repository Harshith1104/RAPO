"""Small candidate7 subclass: new binding and read-only evaluation wrapper."""
from pathlib import Path

from research.safety_stabilization.adapter import SafetyRecorder as Previous
from research.nse_data_recovery.controls import digest
from research.prospective_b45.ledger import sha
from .binding import ROOT, VERSION, read, validate
from .evaluation import snapshot_evaluate


class SafetyRecorder(Previous):
    def _settings(self):
        c=read(self.path);self.config_hash=digest(self.path)
        if c['schema_version']!='B491_OPERATOR_CONFIG_V1' or c['namespace']!=('SYNTHETIC_QA' if self.qa else 'REAL_OBSERVATION'):raise PermissionError('CONFIG_NAMESPACE_OR_VERSION')
        f=Path(c['protocol_file'])
        if f.name.startswith('.env') or digest(f)!=c['protocol_sha256']:raise ValueError('PROTOCOL_FILE_CHANGED')
        p=read(f);validate(p,c['protocol_hash'])
        if sha(p['processing'])!=c['processing_hash']:raise ValueError('PROCESSING_HASH_MISMATCH')
        target=Path(c['ledger']).resolve()
        if self.qa and target.is_relative_to((ROOT/'paper_trading/runtime').resolve()):raise PermissionError('QA_CANNOT_TARGET_EXISTING_RUNTIME')
        if not self.qa and target!=Path(p['recorder']['genuine_destination']).resolve():raise PermissionError('WRONG_GENUINE_DESTINATION')
        self.config,self.protocol=c,p;return c,p

    def preflight(self,calendar,bundle,signal):
        result=super().preflight(calendar,bundle,signal)
        if result.get('candidate') is not None:result['candidate']['processing_version']=VERSION
        return result

    def evaluate(self,calendar=None):
        return snapshot_evaluate(self,calendar)
