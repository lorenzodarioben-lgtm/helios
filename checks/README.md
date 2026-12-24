# Checks

The tests in [`tests/`](../tests) are about the engine and stay as they were submitted. The checks here cover what is published around it. The [checks workflow](../.github/workflows/ci.yml) runs all of them on every push.

| Command | What it checks |
|---|---|
| `python checks/evidence.py` | Every shipped file under `src`, `include`, `tests` and `results` against the hashes recorded before the Observatory was built |
| `python checks/engine.py --build build` | Runs CTest and reads its output: fails if OpenMP or MPI is missing, or if any of the 11 backend configurations or the one-tile and stalled-worker cases did not run |
| `python -m unittest discover -s checks` | The numbers, links, pictures and film on the README and the film page |
| `python -m unittest discover -s scripts/observatory` | The data behind the Observatory, and its liquid cursor |
| `npm ci --prefix checks`, `npx --prefix checks playwright install chromium firefox`, `npm test --prefix checks` | The Observatory, its deep links and the film page in real browsers |

## Archive only

The full archive of raw images and logs is several times larger than this repository, and parts of it are ignored by Git. Three kinds of check need it and are therefore not part of the workflow:
- hashing the raw PPM images (`scripts/verify_experiment.py` reports how many it found);
- comparing the sources with the frozen commit `e2c13e2` in Git. That commit belongs to the private development history. `evidence.py` compares the same files by hash instead;
- `scripts/observatory/validate_observatory.py`, which expects the archive. In a clone of this repository, four of its checks cannot pass: the full snapshot, the comparison with the frozen commit, the source excerpts and the hashes of the report files.
