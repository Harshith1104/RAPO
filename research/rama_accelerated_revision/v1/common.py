"""New inactive revision namespace and private reuse of sealed source bytes."""
import hashlib,importlib.util,json,os,sys,tempfile,re
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'outputs/rama_x_accelerated_revision/v1'
RANK=ROOT/'outputs/rama_rank_final_registration_decision/v1'
CODE=Path(__file__).resolve().parent
def now():return datetime.now(timezone.utc).isoformat()
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(value):return hashlib.sha256(canonical(value).encode()).hexdigest()
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def save(p,obj):
 p=Path(p);assert p.resolve().is_relative_to(OUT) or p.resolve().is_relative_to(RANK)
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('x') as f:json.dump(obj,f,indent=2,allow_nan=False);f.write('\n')
def report(folder,name,text):
 with (folder/name).open('x') as f:f.write(readable(text.strip())+'\n')
def readable(text):
 """Format prose only, preserving inline/fenced code and exact URLs."""
 def segment(s):
  prefixes='candidate Stage about above after adding and around assumed before below both but by calibration calendar containing current date dates defined design despite each effective evaluation exactly first for from full gives has horizon in including interleaved interval is least matched maximum mean median minimum missing monthly most negative next no normal not observed of old on one only ordinary original outcome over paired paragraph per positive precision prior produces qualified quality rank reference remains require requires retains roughly rows sample scheduled score sector section selected separate session since specified spending stage stock sum supported target that the then through to total turnover under usable uses using validation versus was weekly when which window with without within year Candidate Base The Exactly At Plus Stage Applying Selecting'.split()
  s=re.sub(r'\b('+'|'.join(prefixes)+r')(?=\d)',r'\1 ',s)
  s=re.sub(r'(?<=\d)(calendar|years|months|days|hours|cycles|stocks|names|rows|sessions|dates|intervals|levels|million|source|scheduled|effective|session|capital)\b',r' \1',s)
  s=re.sub(r',(?=[A-Za-z])',', ',s);s=re.sub(r';(?=[A-Za-z])','; ',s)
  s=re.sub(r'(?<=[a-z])\.(?=[A-Z])','. ',s)
  s=re.sub(r'(?<=[a-z])\.([0-9]{3,})',r' .\1',s)
  return s
 lines=[];fenced=False
 for line in text.splitlines():
  if line.startswith('```'):fenced=not fenced;lines.append(line);continue
  if fenced:lines.append(line);continue
  parts=re.split(r'(`[^`]*`|https?://[^\s)>]+)',line)
  lines.append(''.join(p if i%2 else segment(p) for i,p in enumerate(parts)))
 return '\n'.join(lines)+'\n'
def load(name,p):
 spec=importlib.util.spec_from_file_location(name,p);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
def reuse():
 """Temporary module bindings only; never edit or execute old producer scripts."""
 path=ROOT/'research/rama_accelerated/v1'
 helper=load('_revision_old_common',path/'common.py');helper.B=OUT;helper.A=RANK
 prior={name:sys.modules.get(name) for name in ['common','archive']}
 try:
  sys.modules['common']=helper
  arch=load('_revision_old_archive',path/'archive.py');sys.modules['archive']=arch
  evaluation=load('_revision_old_evaluation',path/'evaluation.py')
  fixtures=load('_revision_old_fixtures',path/'fixtures.py')
 finally:
  for name,value in prior.items():
   if value is None:sys.modules.pop(name,None)
   else:sys.modules[name]=value
 return arch,evaluation,fixtures
def atomic_object(folder,name,body):
 """Content-addressed exclusive publication; repeat bytes are idempotent."""
 folder=Path(folder);folder.mkdir(parents=True,exist_ok=True);target=folder/name
 if target.exists():
  if target.read_bytes()!=body:raise ValueError('IMMUTABLE_OBJECT_CONFLICT')
  return target
 fd,tmp=tempfile.mkstemp(prefix='.prepared_',dir=folder)
 try:
  with os.fdopen(fd,'wb') as f:f.write(body);f.flush();os.fsync(f.fileno())
  try:os.link(tmp,target)
  except FileExistsError:
   if target.read_bytes()!=body:raise ValueError('IMMUTABLE_OBJECT_CONFLICT')
  directory=os.open(folder,os.O_RDONLY)
  try:os.fsync(directory)
  finally:os.close(directory)
 finally:Path(tmp).unlink(missing_ok=True)
 return target
