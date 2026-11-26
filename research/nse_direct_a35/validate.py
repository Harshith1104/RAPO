"""Full regression/preservation validation; never invokes an old experiment."""
from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess
import sys
from research.nse_data_recovery.controls import digest,json_new,write_new
from .download import ROOT,OUT


def preservation():
    frozen=json.loads((OUT/"protected_before.json").read_text())["files"]
    changed=[p for p,h in frozen.items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h]
    return dict(protected_files=len(frozen),unchanged=len(frozen)-len(changed),changed=changed,
                baseline_sha256=digest(OUT/"protected_before.json"))


def main():
    check=preservation()
    if check["changed"]:raise ValueError("prior artifact changed")
    tests=[]
    for name,cmd in [("python_tests",[sys.executable,"-m","pytest","-q"]),
                     ("cpp_build",["cmake","--build","hft_engine/build-release","-j2"]),
                     ("cpp_tests",["ctest","--test-dir","hft_engine/build-release","--output-on-failure"])]:
        at=datetime.now(timezone.utc).isoformat()
        p=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True)
        log=p.stdout+p.stderr;write_new(OUT/(name+".log"),log.encode())
        tests.append(dict(name=name,command=cmd,started_utc=at,finished_utc=datetime.now(timezone.utc).isoformat(),
            exit_code=p.returncode,log_sha256=digest(OUT/(name+".log")),summary=[s for s in log.splitlines() if " passed" in s or "tests passed" in s]))
        print(name,p.returncode,tests[-1]["summary"],flush=True)
        if p.returncode:
            json_new(OUT/"failed_validation.json",dict(tests=tests,preservation=preservation()))
            raise RuntimeError("validation failed")
    check=preservation()
    if check["changed"]:raise ValueError("prior artifact changed")
    json_new(OUT/"validation_receipt.json",dict(schema_version="direct-validation-v1",tests=tests,preservation=check))


if __name__=="__main__":main()
