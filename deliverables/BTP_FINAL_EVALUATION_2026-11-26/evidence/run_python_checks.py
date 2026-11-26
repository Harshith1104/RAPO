"""Run existing tests with a project write fence and disposable pytest state."""
import errno
import os
import sys
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

EVIDENCE = Path(__file__).resolve().parent
ROOT = EVIDENCE.parents[2]
sys.path.insert(0, str(ROOT))

def project_path(value):
    if isinstance(value, (str, bytes, os.PathLike)):
        path = Path(os.fsdecode(value)).resolve()
        return path if path.is_relative_to(ROOT) else None
    return None

def protected(value):
    path = project_path(value)
    return path is not None and not path.is_relative_to(EVIDENCE)

def hook(event, args):
    if event == "open":
        path, _, flags = args
        if isinstance(path,(str,bytes,os.PathLike)) and Path(os.fsdecode(path)).name.startswith(".env"):
            if project_path(path) is not None:
                raise PermissionError("Evaluation suite cannot access project secrets")
        if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND) and protected(path):
            if flags & os.O_EXCL and flags & os.O_CREAT and os.path.lexists(path):
                raise FileExistsError(errno.EEXIST, "Protected existing file", path)
            raise PermissionError(f"Evaluation suite blocked protected write: {path}")
    elif event in {"os.remove", "os.rmdir", "os.truncate", "os.chmod", "os.utime", "os.mkdir"}:
        if protected(args[0]):
            raise PermissionError(f"Evaluation suite blocked protected mutation: {args[0]}")
    elif event in {"os.rename", "os.link", "os.symlink"} and any(protected(p) for p in args[:2]):
        raise PermissionError("Evaluation suite blocked protected replacement")
    elif event == "sqlite3.connect":
        location = os.fsdecode(args[0])
        uri = urlsplit(location) if location.startswith("file:") else None
        path = unquote(uri.path) if uri else location
        options = parse_qs(uri.query) if uri else {}
        if protected(path) and not (options.get("mode")==["ro"] and options.get("immutable")==["1"]):
            raise PermissionError(f"Evaluation suite requires isolated SQLite fixtures: {path}")
    elif event == "socket.connect":
        address = args[1]
        if not isinstance(address, tuple) or address[0] not in {"127.0.0.1", "::1"}:
            raise PermissionError("Evaluation suite blocked external connection")

if __name__ == "__main__":
    sys.addaudithook(hook)
    import pytest
    group, *paths = sys.argv[1:]
    with tempfile.TemporaryDirectory(prefix="quantlab-tests-") as scratch:
        raise SystemExit(pytest.main(["-q", "-p", "no:cacheprovider", "--import-mode=importlib",
            "--basetemp", str(Path(scratch)/"fixtures"),
            "--junitxml", str(EVIDENCE/f"{group}.xml"), *paths]))
