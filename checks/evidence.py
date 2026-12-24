"""Compare the shipped engine and evidence with the hashes recorded before the Observatory was built.

  python checks/evidence.py

The snapshot (assets/observatory/provenance/pre-sprint-integrity.json) covers the full archive. Files that Git does not
ship are counted as absent, never as verified. Git may write the line ends of text files differently on another machine,
so a text file whose only difference is its line ends counts as unchanged, and is counted separately. The report folder
is left out, because three of its files were revised on purpose after the snapshot.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "assets/observatory/provenance/pre-sprint-integrity.json"
ENGINE = ("src/", "include/", "tests/")


def state(path, entry):
    """same, same-text (only the line ends differ), changed or absent"""
    if not path.is_file():
        return "absent"
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() == entry["sha256"]:
        return "same"
    if b"\0" not in data:
        unix = data.replace(b"\r\n", b"\n")
        if entry["sha256"] in (hashlib.sha256(unix).hexdigest(), hashlib.sha256(unix.replace(b"\n", b"\r\n")).hexdigest()):
            return "same-text"
    return "changed"


def check():
    snap = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    entries = {f["path"]: f for f in snap["files"] if not f["path"].startswith("report/") and "__pycache__" not in f["path"]}
    shipped = set(subprocess.run(["git", "-c", "safe.directory=*", "ls-files", "-z", "src", "include", "tests", "results"], cwd=ROOT,
                                 capture_output=True, check=True).stdout.decode("utf-8").split("\0")) - {""}
    found, problems = {"same": [], "same-text": [], "changed": [], "absent": []}, []
    for path, entry in entries.items():
        found[state(ROOT / path, entry)].append(path)
    problems += [f"changed since the snapshot: {p}" for p in found["changed"]]
    problems += [f"part of the engine, but missing: {p}" for p in found["absent"] if p.startswith(ENGINE)]
    problems += [f"tracked by Git, but missing: {p}" for p in found["absent"] if p in shipped]
    problems += [f"not in the snapshot: {p}" for p in sorted(shipped - set(entries)) if p.startswith(ENGINE)]
    if not shipped:
        problems.append("Git lists no files here, so nothing was compared")
    return snap, found, sorted(shipped - set(entries)), problems


def main():
    snap, found, new, problems = check()
    print(f"frozen source {snap['frozen_source'][:7]}, snapshot of {snap['created_utc']}")
    print(f"{len(found['same'])} files identical to the byte, {len(found['same-text'])} identical except for line ends")
    print(f"{len(found['absent'])} files of the full archive are not part of this repository and were not checked")
    for p in new:
        print(f"added after the snapshot: {p}")
    for p in problems:
        print(f"PROBLEM {p}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
