"""Execute preservation checks only. No research experiment runner is invoked."""
from datetime import datetime, timezone
import json
import subprocess
import sys
from .discover import ROOT, OUT
from .controls import digest, json_new, write_new


def protected_check():
    frozen = json.loads((OUT / "protected_before.json").read_text())["files"]
    # Two NEW bootstrap files existed when the initial snapshot was recorded;
    # they are phase-owned implementation, not a pre-existing research artifact.
    protected = {p: h for p, h in frozen.items() if not p.startswith("research/nse_data_recovery/")}
    changed = [p for p, h in protected.items() if not (ROOT / p).is_file() or digest(ROOT / p) != h]
    return {"protected_files": len(protected), "unchanged": len(protected) - len(changed), "changed": changed,
            "baseline_sha256": digest(OUT / "protected_before.json"),
            "excluded_new_bootstrap_files": sorted(set(frozen) - set(protected))}


def main(label=""):
    assert not protected_check()["changed"]
    results = []
    for name, cmd in [
        ("python_tests", [sys.executable, "-m", "pytest", "-q"]),
        ("cpp_build", ["cmake", "--build", "hft_engine/build-release", "-j2"]),
        ("cpp_tests", ["ctest", "--test-dir", "hft_engine/build-release", "--output-on-failure"]),
    ]:
        started = datetime.now(timezone.utc).isoformat()
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        log = r.stdout + r.stderr
        write_new(OUT / (name + label + ".log"), log.encode())
        results.append(dict(name=name, command=cmd, started_utc=started,
            finished_utc=datetime.now(timezone.utc).isoformat(), exit_code=r.returncode,
            log_sha256=digest(OUT / (name + label + ".log")),
            summary=[s for s in log.splitlines() if " passed" in s or "tests passed" in s]))
        print(name, r.returncode, results[-1]["summary"], flush=True)
        if r.returncode:
            json_new(OUT / "failed_validation.json", results)
            raise RuntimeError(name + " failed; gate remains blocked")
    check = protected_check()
    json_new(OUT / ("validation_receipt" + label + ".json"), dict(schema_version="recovery-validation-v1", tests=results, preservation=check))
    if check["changed"]:
        raise RuntimeError("protected files changed")


if __name__ == "__main__":
    main()
