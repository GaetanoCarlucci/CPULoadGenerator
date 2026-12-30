# Tests

## What runs in CI

On every push and pull request to `master`, the [CI workflow](../.github/workflows/ci.yml) runs:

- **Python 3.14** on Ubuntu, macOS and Windows, plus 3.11 and 3.15 on Ubuntu (the signal tests are skipped on Windows)
- After `pip install -r requirements-dev.txt`:
  - `python -m pytest` (command line, controller, signals and load accuracy)
  - `python tests/pid.py`
  - `python tests/feed_forward.py`

If the tests pass and both scripts complete without errors, the build passes. They produce data files and PNGs in the current working directory (repo root when run from CI).

## Scripts

| Script | Run in CI | Description |
|--------|-----------|-------------|
| **pid.py** | Yes | Closed-loop (PI) test: runs a sequence of CPU targets, records dynamics, saves `pid_data` and PNGs (e.g. `PID.png`, `PID Actuation.png`). |
| **feed_forward.py** | Yes | Open-loop test: runs a sequence of sleep times, records dynamics, saves `feed_forward_data` and `FeedForward.png`. |
| **identification.py** | No | Identification script: sweep sleep times, estimate CPU load, scatter plots. Run manually from project root if needed. |
| **identification2.py** | No | Alternative identification: sleep-time sequence and dynamics plot. Run manually from project root if needed. |

## How to run (same as CI)

From the **project root**:

```bash
pip install -r requirements-dev.txt
python -m pytest
python tests/pid.py
python tests/feed_forward.py
```

Run from the project root so imports (`utils`, `cpu_load_generator`) resolve correctly.
