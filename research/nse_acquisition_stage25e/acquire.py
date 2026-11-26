from datetime import datetime,timezone
import hashlib
from pathlib import Path
import time
from urllib.parse import urlparse
import urllib.request

from research.nse_manual_bhavcopy.parser import parse
from research.nse_provenance_stage25.controls import ProvenanceError
from research.nse_provenance_stage25.pipeline import save,sha


def fetch_small(plan,out,sessions,*,opener=None,pause=None):
    """At most two ordinary HTTPS requests; no retries, alternate hosts or cookies."""
    opener=opener or urllib.request.urlopen
    pause=pause or time.sleep
    attempted=0;consecutive_failures=0;halt=False;rows=[]
    for item in plan:
        record=dict(item)
        if item.get("local_path"):
            record["acquisition_status"]="EXISTING_LOCAL_NOT_NEW_ACQUISITION"
        elif halt or attempted>=2:
            record["acquisition_status"]="NOT_ATTEMPTED_BOUNDED_LIMIT_OR_STOP"
        else:
            if attempted:
                pause(2.)
            url=item["candidate_official_url"]
            host=urlparse(url)
            if host.scheme!="https" or host.hostname!="nsearchives.nseindia.com" or host.username or host.password:
                raise ProvenanceError("only planned ordinary official NSE HTTPS archives permitted")
            attempted+=1
            record["retrieval_started_utc"]=datetime.now(timezone.utc).isoformat()
            try:
                with opener(url,timeout=8) as response:
                    final=response.geturl()
                    if urlparse(final).hostname!="nsearchives.nseindia.com" or Path(urlparse(final).path).name!=Path(host.path).name or response.status!=200:
                        raise ProvenanceError("unexpected source redirect/status")
                    payload=response.read(2_000_001)
                    record.update(http_status=response.status,final_url=final,last_modified_header=response.headers.get("Last-Modified"))
                if len(payload)>2_000_000:
                    raise ProvenanceError("archive response exceeds 2 MB")
                name=Path(host.path).name
                parsed=parse(payload,name,sessions=sessions) # verifies original ZIP CRC on read
                if parsed["session"]!=item["session"] or parsed["missing_pilots"]:
                    raise ProvenanceError("wrong session or incomplete five-EQ coverage")
                directory=out/"original_downloads";directory.mkdir(exist_ok=True)
                path=directory/name
                if path.exists():
                    raise ProvenanceError("refuse to overwrite an existing source archive")
                path.write_bytes(payload)
                digest=hashlib.sha256(payload).hexdigest()
                if sha(path)!=digest:
                    raise ProvenanceError("saved archive checksum mismatch")
                finished=datetime.now(timezone.utc)
                metadata={"source_url":url,"download_date":finished.date().isoformat(),"trading_session":parsed["session"],"sha256":digest,"attestation":"downloaded_unmodified_from_official_nse","attested_by":"bounded normal HTTPS retrieval recorded by Stage 2.5E","retrieval_finished_utc":finished.isoformat()}
                save(Path(str(path)+".provenance.json"),metadata)
                record.update(acquisition_status="DOWNLOADED_PARSED_AND_HASH_VERIFIED",saved_path=str(path),sha256=digest,bytes=len(payload))
                consecutive_failures=0
            except Exception as exc:
                record.update(acquisition_status="ATTEMPT_FAILED_NO_VERIFIED_ARCHIVE",error=f"{type(exc).__name__}: {exc}")
                consecutive_failures+=1
                status=getattr(exc,"code",None)
                if status in (401,403,429) or consecutive_failures>=2:
                    halt=True
            record["retrieval_finished_utc"]=datetime.now(timezone.utc).isoformat()
        rows.append(record)
        save(out/"acquisition_receipt.json",{"requests_limit":2,"timeout_seconds":8,"minimum_pause_seconds":2,"retry_count":0,"attempted_requests":attempted,"records":rows,"no_access_bypass":True})
    return rows
