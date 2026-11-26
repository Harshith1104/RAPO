"""Reuse the sealed inactive collector; add synthetic-only evidence projections."""
import json
from datetime import datetime,timezone
from common import *
prior=sealed_private('collector')
InactiveCollector=prior.InactiveCollector
instant=prior.instant

def snapshot(archive,cutoff,review):
 if archive.capture_class!='SYNTHETIC_QA':raise PermissionError('SYNTHETIC_EVALUATION_ONLY')
 events=archive.as_of(cutoff);groups={};known={e['event_hash']:e for e in events}
 for event in events:
  p=event['payload'];m=p['intent']['metadata']
  groups.setdefault((m['kind'],m['logical_key']),[]).append(event)
 selected=[]
 for key,versions in sorted(groups.items()):
  roots=[e for e in versions if not e['payload']['intent']['metadata'].get('amends')]
  if len(roots)!=1:raise ValueError('AMBIGUOUS_SOURCE_ROOT')
  used={e['payload']['intent']['metadata'].get('amends') for e in versions};leaves=[e for e in versions if e['event_hash'] not in used]
  if len(leaves)!=1:raise ValueError('AMBIGUOUS_AMENDMENT_BRANCH')
  cursor=leaves[0];visited=set()
  while cursor['payload']['intent']['metadata'].get('amends'):
   parent=cursor['payload']['intent']['metadata']['amends']
   if parent in visited or parent not in known:raise ValueError('BROKEN_AMENDMENT_LINEAGE')
   visited.add(parent);cursor=known[parent]
  if cursor['event_hash']!=roots[0]['event_hash']:raise ValueError('BROKEN_AMENDMENT_ROOT')
  selected.append(leaves[0])
 if {e['payload']['intent']['metadata']['kind'] for e in selected}!={'MASTER','BARS','ACTIONS','STATUS','EXIT','CALENDAR'}:raise ValueError('MISSING_COMPLETE_SOURCE_KIND')
 for kind in ['MASTER','ACTIONS','STATUS','EXIT','CALENDAR']:
  if sum(e['payload']['intent']['metadata']['kind']==kind for e in selected)!=1:raise ValueError('AMBIGUOUS_MULTIPLE_LOGICAL_EXPORTS')
 refs=sorted(e['event_hash'] for e in selected)
 if review.get('class')!='SYNTHETIC_QA' or review.get('complete_scopes')!=['MASTER','IDENTITY','ACTIONS','STATUS','EXIT','UNITS','CALENDAR'] or sorted(review.get('source_event_hashes',[]))!=refs:raise ValueError('COMPLETE_SCOPE_REVIEW_MISSING_OR_STALE')
 if instant(review['reviewed_at'])>=instant(cutoff):raise ValueError('LATE_SCOPE_REVIEW')
 docs={}
 with archive.connect() as c:
  for e in selected:
   p=e['payload'];m=p['intent']['metadata']
   if p['validation']['format_status']!='PASS':raise ValueError('SOURCE_QUARANTINED')
   raw=c.execute('SELECT raw FROM objects WHERE sha256=?',(p['intent']['body_sha256'],)).fetchone()[0]
   if hashlib.sha256(raw).hexdigest()!=p['intent']['body_sha256']:raise ValueError('SOURCE_HASH_CHANGED')
   decoded=json.loads(raw)
   if m['kind'] in docs:
    existing=docs[m['kind']]
    if any(existing.get(k)!=decoded.get(k) for k in ['asof_session','export_complete','schema','kind']):raise ValueError('MIXED_SHARD_SCOPE')
    existing['records'].extend(decoded['records'])
   else:docs[m['kind']]=decoded
 body=dict(data_class='SYNTHETIC_QA',cutoff=cutoff,source_event_hashes=refs,source_body_hashes=sorted(e['payload']['intent']['body_sha256'] for e in selected),documents=docs,scope_review=review)
 return body|dict(snapshot_hash=sha(body),genuine_forward_qualification=False)

def review_for(events,*,reviewed_at=None):
 return dict(class_ignored=False,**{'class':'SYNTHETIC_QA'},complete_scopes=['MASTER','IDENTITY','ACTIONS','STATUS','EXIT','UNITS','CALENDAR'],
  source_event_hashes=sorted(e['event_hash'] for e in events),reviewed_at=reviewed_at or now(),human_authority=False)
