"""Complete the collected suite by running only nodes absent from prior fresh XML."""
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

EVIDENCE=Path(__file__).resolve().parent
ROOT=EVIDENCE.parents[2]
def results(p, lookup):
    for case in ET.parse(p).iter("testcase"):
        if case.get("classname") is None and case.get("name") is None and len(case)==0:
            continue  # Pytest emits an unnamed record for the interrupted case.
        node=lookup[case.get("classname"),case.get("name")]
        if case.find("error") is not None:
            status="error"
        elif case.find("failure") is not None:
            status="failed"
        elif case.find("skipped") is not None:
            status="xfail" if case.find("skipped").get("type")=="pytest.xfail" else "skipped"
        else:
            status="passed"
        yield node,status
if __name__=="__main__":
    all_nodes=[s for s in (EVIDENCE/"python-collection.log").read_text().splitlines()
               if ".py::" in s and not s.startswith(("-", " "))]
    assert len(all_nodes)==len(set(all_nodes))==950
    lookup={}
    for node in all_nodes:
        path,*members=node.split("::")
        signature=(".".join([path.removesuffix(".py").replace("/","."),*members[:-1]]),members[-1])
        assert signature not in lookup
        lookup[signature]=node
    fresh={}
    for name in ("python-corrected","backend"):
        for node,status in results(EVIDENCE/f"{name}.xml",lookup):
            assert node in all_nodes,node
            assert node not in fresh,node
            fresh[node]={"status":status,"receipt":name+".xml"}
    remaining=[s for s in all_nodes if s not in fresh]
    batches=[remaining[i::4] for i in range(4)]
    env=os.environ|{"OPENBLAS_NUM_THREADS":"1","OMP_NUM_THREADS":"1","MKL_NUM_THREADS":"1",
                    "PYTHONDONTWRITEBYTECODE":"1"}
    receipt={"collected":len(all_nodes),"already_executed":len(fresh),"remaining":len(remaining),
             "initial_receipts":["python-corrected.xml","backend.xml"],"batches":[]}
    workers=[]
    for i,names in enumerate(batches,1):
        group=f"python-remaining-{i}"
        command=[sys.executable,"-B",str(EVIDENCE/"run_python_checks.py"),group,*names]
        stream=(EVIDENCE/f"{group}.log").open("x")
        proc=subprocess.Popen(command,cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT)
        workers.append((group,proc,stream,names))
        receipt["batches"].append({"receipt":group+".xml","nodes":names})
    (EVIDENCE/"python_remaining_selection.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print({k:v for k,v in receipt.items() if k!="batches"},flush=True)
    for group,proc,stream,names in workers:
        code=proc.wait()
        stream.close()
        (EVIDENCE/f"{group}.exit").write_text(str(code)+"\n")
        assert code in (0,1),f"{group} exited {code}"
        got=dict(results(EVIDENCE/f"{group}.xml",lookup))
        assert set(got)==set(names),(group,set(names)-set(got))
        for node,status in got.items():
            assert node not in fresh
            fresh[node]={"status":status,"receipt":group+".xml"}
    assert set(fresh)==set(all_nodes)
    from collections import Counter
    totals=dict(Counter(r["status"] for r in fresh.values()))
    (EVIDENCE/"python_all_fresh_results.json").write_text(json.dumps(
        dict(counts=totals,unique=len(fresh),results=fresh),indent=2)+"\n")
    print(totals)
