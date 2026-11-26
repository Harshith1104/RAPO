from __future__ import annotations

import os
import subprocess
from pathlib import Path
from urllib.parse import urlparse

from .integrity import sha256_file, verify_file
from .models import DownloadResult, DownloadSpec


class DownloadInterrupted(RuntimeError):
    """Testable interruption that deliberately leaves a resumable .part file."""


def _copy_local(source: Path, part: Path, offset: int, interrupt_after: int | None) -> None:
    written = 0
    with source.open("rb") as src, part.open("ab" if offset else "wb") as dst:
        src.seek(offset)
        while chunk := src.read(1024 * 1024):
            if interrupt_after is not None and written + len(chunk) > interrupt_after:
                keep = max(0, interrupt_after - written)
                dst.write(chunk[:keep])
                raise DownloadInterrupted("deliberate download interruption")
            dst.write(chunk)
            written += len(chunk)


def download(
    spec: DownloadSpec,
    *,
    timeout: int = 60,
    interrupt_after: int | None = None,
) -> DownloadResult:
    """Download without silent overwrite, resuming a verified partial transfer.

    Existing complete files are accepted only when their size/checksum agrees with
    the requested object.  A conflicting file is never overwritten.
    """

    destination = spec.destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        digest = verify_file(destination, spec.expected_size, spec.expected_sha256)
        return DownloadResult(str(destination), destination.stat().st_size, digest, False, True)

    part = destination.with_name(destination.name + ".part")
    offset = part.stat().st_size if part.exists() else 0
    resumed = offset > 0
    parsed = urlparse(spec.url)

    if parsed.scheme == "file":
        _copy_local(Path(parsed.path), part, offset, interrupt_after)
    else:
        if interrupt_after is not None:
            raise ValueError("interrupt_after is supported only for deterministic file:// tests")
        command = [
            "curl", "--fail", "--location", "--silent", "--show-error",
            "--retry", "3", "--connect-timeout", str(timeout), "--continue-at", "-",
            "--output", str(part), spec.url,
        ]
        completed = subprocess.run(command, check=False)
        if completed.returncode != 0:
            raise RuntimeError(
                f"download failed with curl exit {completed.returncode}; partial file retained: {spec.url}"
            )

    digest = verify_file(part, spec.expected_size, spec.expected_sha256)
    os.replace(part, destination)
    return DownloadResult(str(destination), destination.stat().st_size, digest, resumed, False)


def detect_duplicate_content(paths: list[Path]) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = {}
    for path in paths:
        if path.is_file():
            grouped.setdefault(sha256_file(path), []).append(str(path))
    return {digest: members for digest, members in grouped.items() if len(members) > 1}
