"""Run the engine's own test suite and make sure that it really tested everything.

  python checks/engine.py --build build [--config Release]

CMake leaves OpenMP and MPI out quietly when it does not find them, and CTest is then green with far fewer cases. This
script fails in that situation. It also fails if a test or one of the backend configurations disappears.
"""
import argparse
import re
import subprocess
import sys

TESTS = ["core", "cli_help", "backend_validation", "bvh_validation", "cli_validation", "benchmark_analysis"]
CONFIGURATIONS = ["sequential-r1-t1", "openmp-r1-t1", "openmp-r1-t2", "openmp-r1-t4", "mpi-static-r1-t1", "mpi-static-r2-t1",
                  "mpi-dynamic-r2-t1", "mpi-dynamic-r4-t1", "hybrid-static-r2-t2", "hybrid-dynamic-r2-t2", "hybrid-adaptive-r2-t2"]
EDGE_CASES = ["tiny-sequential", "tiny-mpi-static", "tiny-mpi-dynamic", "tiny-hybrid-adaptive", "tiny-hybrid-adaptive-stalled"]


def audit(output):
    """Problems in the verbose output of CTest, as a list of sentences."""
    problems = []
    for name in TESTS:
        if not re.search(rf"Test\s+#\d+: {name} \.+\s+Passed", output):
            problems.append(f"test {name} did not run and pass")
    lines = dict(re.findall(r"^\d+: (\S+) ([0-9a-f]{16})\s*$", output, re.M))
    for group, names in (("configuration", CONFIGURATIONS), ("edge case", EDGE_CASES)):
        problems += [f"{group} {n} is missing" for n in names if n not in lines]
        hashes = {lines[n] for n in names if n in lines}
        if len(hashes) > 1:
            problems.append(f"{group}s disagree: {sorted(hashes)}")
    if f"Validated {len(CONFIGURATIONS)} backend configurations" not in output:
        problems.append(f"the backend validator did not report {len(CONFIGURATIONS)} configurations")
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build", required=True)
    ap.add_argument("--config")
    a = ap.parse_args()
    p = subprocess.run(["ctest", "--test-dir", a.build, "-V", "--no-tests=error"] + (["-C", a.config] if a.config else []),
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    print(p.stdout)
    problems = audit(p.stdout) + ([f"ctest ended with {p.returncode}"] if p.returncode else [])
    for x in problems:
        print(f"PROBLEM {x}")
    if not problems:
        print(f"{len(TESTS)} tests, {len(CONFIGURATIONS)} backend configurations and {len(EDGE_CASES)} edge cases ran and agree")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
