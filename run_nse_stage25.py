"""Bounded five-stock provenance audit. Never calls research strategy runners."""
from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess
import sys

from research.nse_provenance_stage25.pipeline import prepare,build,sha,save,preserve,OUT
from research.nse_provenance_stage25.reporting import reports


def run():
    root=Path(__file__).resolve().parent
    out,frozen=prepare(root)
    if (out/"completion_receipt.json").exists():
        receipt=json.loads((out/"completion_receipt.json").read_text())
        for name,value in receipt["output_sha256"].items():
            if sha(out/name)!=value:
                raise RuntimeError(f"saved output changed: {name}")
        return {"status":"READ_EXISTING_COMPLETED_AUDIT","execution":"BLOCKED"}
    build(root,out)
    tests=[]
    for name,command in [("all_python_tests",[sys.executable,"-m","pytest","-q"]),("cpp_release_build",["cmake","--build","hft_engine/build-release","-j2"]),("cpp_release_tests",["ctest","--test-dir","hft_engine/build-release","--output-on-failure"])]:
        attempt=1
        stem=name
        while (out/(stem+".log")).exists():
            attempt+=1;stem=f"{name}_attempt{attempt}"
        result=subprocess.run(command,cwd=root,capture_output=True,text=True)
        log=result.stdout+result.stderr
        (out/(stem+".log")).write_text(log)
        record={"name":stem,"command":" ".join(command),"exit_code":result.returncode,"summary":"; ".join(l for l in log.splitlines() if " passed" in l or "tests passed" in l),"executed_at_utc":datetime.now(timezone.utc).isoformat()}
        tests.append(record);save(out/(stem+".json"),record)
        if result.returncode:
            raise RuntimeError(f"{name} failed; retained log {stem}")
    validation={"schema_version":"stage25-validation-v1","tests":tests,"protected_files_unchanged":preserve(root,frozen["protected_hashes"]),"code_sha256":{str(p.relative_to(root)):sha(p) for p in (root/"research/nse_provenance_stage25").rglob("*") if p.is_file() and "__pycache__" not in p.parts},"runner_sha256":sha(root/"run_nse_stage25.py"),"no_model_fits":True,"no_execution_simulation":True,"stage2_gate_E":"FAIL_PRESERVED","scope":"five-stock provenance audit only"}
    save(out/"validation_receipt.json",validation)
    reports(root,out,validation)
    save(out/"completion_receipt.json",{"schema_version":"stage25-completion-v1","completed_at_utc":datetime.now(timezone.utc).isoformat(),"historical_execution":"BLOCKED","protected_files_unchanged":preserve(root,frozen["protected_hashes"]),"output_sha256":{p.name:sha(p) for p in out.iterdir() if p.is_file()},"report_sha256":{p.name:sha(p) for p in root.glob("A3_4_STAGE2_5_*.md")}})
    return {"status":"COMPLETED_PROVENANCE_AUDIT","execution":"BLOCKED","output":str(out)}


if __name__=="__main__":
    print(run())
