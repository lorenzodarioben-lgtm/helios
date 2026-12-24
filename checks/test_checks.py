"""The checks themselves must be able to fail."""
import hashlib
import tempfile
import unittest
from pathlib import Path

import engine
import evidence


def ctest_output(tests=engine.TESTS, configurations=engine.CONFIGURATIONS, odd=None):
    lines = [f"3: {n} {'f' * 16 if n == odd else 'a' * 16}" for n in configurations + engine.EDGE_CASES]
    lines += [f"3: Validated {len(configurations)} backend configurations"]
    return "\n".join(lines + [f"{i}/6 Test #{i}: {n} ........   Passed    1.00 sec" for i, n in enumerate(tests, 1)])


class Engine(unittest.TestCase):
    def test_complete_run_passes(self):
        self.assertEqual(engine.audit(ctest_output()), [])

    def test_missing_mpi_is_a_problem(self):
        got = engine.audit(ctest_output(configurations=[c for c in engine.CONFIGURATIONS if c.startswith(("seq", "openmp"))]))
        self.assertTrue(any("hybrid-adaptive-r2-t2 is missing" in p for p in got))
        self.assertTrue(any("did not report 11" in p for p in got))

    def test_missing_test_is_a_problem(self):
        self.assertTrue(engine.audit(ctest_output(tests=engine.TESTS[:-1])))

    def test_one_different_image_is_a_problem(self):
        self.assertTrue(any("disagree" in p for p in engine.audit(ctest_output(odd="openmp-r1-t4"))))


class Evidence(unittest.TestCase):
    def test_states(self):
        entry = {"sha256": hashlib.sha256(b"a\r\nb\r\n").hexdigest()}
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x"
            self.assertEqual(evidence.state(p, entry), "absent")
            for data, want in ((b"a\r\nb\r\n", "same"), (b"a\nb\n", "same-text"), (b"a\nc\n", "changed"), (b"a\nb\n\0", "changed")):
                p.write_bytes(data)
                self.assertEqual(evidence.state(p, entry), want)


if __name__ == "__main__":
    unittest.main()
