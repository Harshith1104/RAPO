"""Full regression tests plus all pre-phase artifact hashes."""
from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess
import sys
from research.nse_data_recovery.controls import digest,json_new,write_new
from .audit import ROOT,OUT as BASE

OUT=BASE.parent/"v2"


def preserve():
    before=json.loads((BASE/"protected_before.json").read_text())["files"]
    extras=json.loads((BASE/"extra_protected.json").read_text())
    bad=[p for p,h in before.items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h]
    bad.extend(p for p,h in extras.items() if not Path(p).is_file() or digest(p)!=h)
    return dict(protected_files=len(before)+len(extras),unchanged=len(before)+len(extras)-len(bad),changed=bad,
        git_status="NOT_A_GIT_REPOSITORY",baseline_sha256=digest(BASE/"protected_before.json"),explicit_hidden_file_hashes=extras)


def main():
    if preserve()["changed"]:raise ValueError("prior artifact modified")
    results=[]
    for name,cmd in [("python_tests",[sys.executable,"-m","pytest","-q"]),
                     ("cpp_build",["cmake","--build","hft_engine/build-release","-j2"]),
                     ("cpp_tests",["ctest","--test-dir","hft_engine/build-release","--output-on-failure"])]:
        start=datetime.now(timezone.utc).isoformat()
        r=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True);log=r.stdout+r.stderr
        write_new(OUT/(name+".log"),log.encode())
        results.append(dict(name=name,command=cmd,started_utc=start,finished_utc=datetime.now(timezone.utc).isoformat(),exit_code=r.returncode,
            sha256=digest(OUT/(name+".log")),summary=[x for x in log.splitlines() if " passed" in x or "tests passed" in x]))
        print(name,r.returncode,results[-1]["summary"],flush=True)
        if r.returncode:
            json_new(OUT/"failed_tests.json",results);raise ValueError("validation failed")
    check=preserve()
    if check["changed"]:raise ValueError("prior artifact modified")
    json_new(OUT/"validation_receipt.json",dict(schema_version="a35c-validation-v2",tests=results,preservation=check))


if __name__=="__main__":main()
