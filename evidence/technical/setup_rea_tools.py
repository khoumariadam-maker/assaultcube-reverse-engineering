"""Install checksum-verified, portable Ghidra/JDK prerequisites for this project.

Uses the official-download manifest created during Phase 1. Downloads use
bounded range requests so interrupted transfers can be resumed. No game code
is executed, and no system-wide PATH changes are made.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import subprocess
import time
import urllib.request


ROOT = Path.home() / "AppData/Local/Programs/rea-tools"
CHUNK = 4 * 1024 * 1024


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def download_part(asset, index):
    start = index * CHUNK
    end = min(start + CHUNK, asset["size"]) - 1
    part = ROOT / (asset["file"] + ".parts") / f"{index:04d}"
    expected = end - start + 1
    if part.exists() and part.stat().st_size == expected:
        return part
    request = urllib.request.Request(
        asset["url"],
        headers={"Range": f"bytes={start}-{end}", "User-Agent": "Academic-REA-Setup"},
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                wanted = f"bytes {start}-{end}/{asset['size']}"
                if response.status != 206 or response.headers.get("Content-Range") != wanted:
                    raise RuntimeError("Server did not honor the requested byte range")
                with part.open("wb") as output:
                    remaining = expected
                    while remaining:
                        data = response.read(min(256 * 1024, remaining))
                        if not data:
                            raise RuntimeError("Truncated download")
                        output.write(data)
                        remaining -= len(data)
            return part
        except Exception:
            if attempt == 2:
                raise
            time.sleep(1)


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    manifest_path = Path(__file__).resolve().parents[1] / "phase1/download-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    for name in ("jdk", "ghidra"):
        asset = manifest[name]
        archive = ROOT / asset["file"]
        if not archive.exists() or sha256(archive) != asset["sha256"]:
            parts_dir = ROOT / (asset["file"] + ".parts")
            parts_dir.mkdir(exist_ok=True)
            count = (asset["size"] + CHUNK - 1) // CHUNK
            print(f"Downloading {name}: {asset['size'] / 1e6:.1f} MB in {count} parts", flush=True)
            with ThreadPoolExecutor(max_workers=8) as workers:
                jobs = [workers.submit(download_part, asset, i) for i in range(count)]
                for done, job in enumerate(as_completed(jobs), 1):
                    job.result()
                    print(f"{name}: {done}/{count} parts ready", flush=True)
            with archive.open("wb") as output:
                for index in range(count):
                    with (parts_dir / f"{index:04d}").open("rb") as source:
                        while data := source.read(1024 * 1024):
                            output.write(data)
        if sha256(archive) != asset["sha256"]:
            raise RuntimeError(f"SHA-256 mismatch for {archive.name}; extraction refused")
        print(f"Verified SHA-256: {name}", flush=True)
        subprocess.run(["tar.exe", "-xf", str(archive), "-C", str(ROOT)], check=True)
        print(f"Extracted: {name}", flush=True)
    print("Portable prerequisites installed. Configure REA and run its doctor next.", flush=True)


if __name__ == "__main__":
    main()
