"""Candidate8 subclass: parse and hash each captured configuration buffer once."""
import base64
import hashlib
import json
from pathlib import Path

from research.safety_snapshot.adapter import SafetyRecorder as Previous
from research.prospective_b45.ledger import sha
from .binding import ROOT,VERSION,validate
from .evaluation import snapshot_evaluate


def read(path):
    """Return parsed document, immutable bytes and SHA-256 of THAT buffer."""
    path=Path(path)
    if path.name.startswith('.env') or path.is_symlink():raise PermissionError('CONFIGURATION_PATH_FORBIDDEN')
    raw=path.read_bytes()
    return json.loads(raw),raw,hashlib.sha256(raw).hexdigest()


def document(kind,path,raw,digest):
    return dict(kind=kind,file=str(Path(path).absolute()),sha256=digest,
                byte_length=len(raw),bytes_base64=base64.b64encode(raw).decode('ascii'))


class SafetyRecorder(Previous):
    def capture_settings(self):
        c,raw,control_hash=read(self.path)
        if c['schema_version']!='B491_OPERATOR_CONFIG_V1' or c['namespace']!=('SYNTHETIC_QA' if self.qa else 'REAL_OBSERVATION'):raise PermissionError('CONFIG_NAMESPACE_OR_VERSION')
        path=Path(c['protocol_file'])
        p,protocol_raw,protocol_digest=read(path)
        if protocol_digest!=c['protocol_sha256']:raise ValueError('PROTOCOL_FILE_CHANGED')
        validate(p,c['protocol_hash'])
        if sha(p['processing'])!=c['processing_hash']:raise ValueError('PROCESSING_HASH_MISMATCH')
        target=Path(c['ledger']).resolve()
        if self.qa and target.is_relative_to((ROOT/'paper_trading/runtime').resolve()):raise PermissionError('QA_CANNOT_TARGET_EXISTING_RUNTIME')
        if not self.qa and target!=Path(p['recorder']['genuine_destination']).resolve():raise PermissionError('WRONG_GENUINE_DESTINATION')
        self.config,self.protocol,self.config_hash=c,p,control_hash
        docs=[document('operator',self.path,raw,control_hash),document('protocol',path,protocol_raw,protocol_digest)]
        return c,p,control_hash,docs

    def _settings(self):
        c,p,_,_=self.capture_settings()
        return c,p

    def preflight(self,calendar,bundle,signal):
        result=super().preflight(calendar,bundle,signal)
        if result.get('candidate') is not None:result['candidate']['processing_version']=VERSION
        return result

    def evaluate(self,calendar=None):
        return snapshot_evaluate(self,calendar)
