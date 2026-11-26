"""Create and verify the pre-repair filesystem checkpoint (no Git required)."""
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inventory(root):
    root = Path(root)
    candidates = []
    for directory in ["src", "tests", "research/nse_alpha", "research/nse_alpha_lab", "outputs", "hft_engine", "research_pipeline"]:
        for path in (root / directory).rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            if directory == "outputs" and "nse_a3_4_1" in path.parts:
                continue
            if directory == "hft_engine" and any(part.startswith("build") for part in path.parts):
                # Existing C++ binaries are checked via CTest; retain result data.
                continue
            candidates.append(path)
    candidates += [p for p in root.glob("*.md") if not p.name.startswith("A3_4_1_")]
    candidates += list(root.glob("*.json")) + list(root.glob("*.csv"))
    candidates += [root / "run_nse_a3_3.py", root / "run_nse_a3_4.py"]
    return {str(path.relative_to(root)): digest(path) for path in sorted(set(candidates))}


def create_checkpoint(root="."):
    root = Path(root).resolve()
    destination = root / "outputs/nse_a3_4_1/checkpoint"
    destination.mkdir(parents=True, exist_ok=True)
    manifest_path = destination / "before.json"
    if manifest_path.exists():
        raise FileExistsError("repair checkpoint already exists; never overwrite it")
    git = subprocess.run(["git", "status", "--short"], cwd=root, capture_output=True, text=True)
    files = inventory(root)
    with zipfile.ZipFile(destination / "legacy_code_checkpoint.zip", "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in files:
            if name.endswith((".py", ".md", ".json")):
                archive.write(root / name, arcname=name)
    manifest = {"schema_version": "a3.4.1-checkpoint-v1", "git_status_exit_code": git.returncode,
                "git_status_stdout": git.stdout, "git_status_stderr": git.stderr,
                "files": files, "checkpoint_zip_sha256": digest(destination / "legacy_code_checkpoint.zip")}
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    reproduced = subprocess.run([
        str(root / ".venv/bin/python"), "-m", "pytest", "research/nse_alpha_lab/tests/test_stage0.py",
        "--runxfail", "-q", "-k", "test_legacy_",
    ], cwd=root, capture_output=True, text=True)
    (destination / "original_failing_regressions.log").write_text(reproduced.stdout + reproduced.stderr)
    if reproduced.returncode == 0 or "4 failed" not in reproduced.stdout:
        raise RuntimeError("the four original defects were not reproduced as failures")
    return {"inventoried_files": len(files), "baseline_failures": 4, "git_available": git.returncode == 0}


def verify_checkpoint(root=".", allowed_changes=()):
    root = Path(root).resolve()
    manifest = json.loads((root / "outputs/nse_a3_4_1/checkpoint/before.json").read_text())
    changes = [name for name, value in manifest["files"].items() if not (root / name).is_file() or digest(root / name) != value]
    unexpected = sorted(set(changes) - set(allowed_changes))
    if unexpected:
        raise RuntimeError(f"protected artifact changed: {unexpected}")
    return {"inventoried_files": len(manifest["files"]), "intentionally_changed": changes, "unexpected_changes": unexpected}


if __name__ == "__main__":
    print(json.dumps(create_checkpoint(), indent=2))
