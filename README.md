# CPU Load Generator

[![CI](https://img.shields.io/github/actions/workflow/status/GaetanoCarlucci/CPULoadGenerator/ci.yml)](https://github.com/GaetanoCarlucci/CPULoadGenerator/actions)
[![License: MIT](https://img.shields.io/:license-mit-green.svg?style=flat)](http://opensource.org/licenses/MIT)
[![Made with Python](https://img.shields.io/badge/Made%20with-Python-1f425f.svg)](https://www.python.org/)

This script generates a fixed CPU load for a finite or indefinite time period, on one or more CPU cores. A **PI controller** is used for this purpose.

You provide the desired CPU load and the CPU core(s) to load. The controller and the CPU monitor run in separate threads.

**Supported platforms:** Linux, macOS, and Windows, all tested in CI. The load is pinned to the chosen cores on Linux and Windows; macOS does not support CPU affinity.

## Theoretical insight

- **Project homepage:** [https://gaetanocarlucci.github.io/CPULoadGenerator/](https://gaetanocarlucci.github.io/CPULoadGenerator/) — more details on the tool.
- **Blog:** [Theoretical explanation of this tool](https://www.gaetanocarlucci.com/posts/cpu-load-generator).

## Dependencies

- **Python 3.11+** (tested with 3.11, 3.14 and 3.15)
- `psutil` (required)
- `matplotlib` (optional, only for `--plot`)

### Setup (Linux and macOS)

Create and activate a virtual environment, then install dependencies:

```bash
cd CPULoadGenerator/
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

To use `--plot`, install `matplotlib` too: `pip install -r requirements-plot.txt`.

Run the script (e.g. 20% load on core 0 for 10 seconds):

```bash
python cpu_load_generator.py -l 0.2 -d 10 -c 0
```

Or make the script executable and run: `chmod +x cpu_load_generator.py` then `./cpu_load_generator.py -l 0.2 -d 10 -c 0`.

**System-wide install (Debian/Ubuntu):** `sudo apt install python3-psutil` (add `python3-matplotlib` for `--plot`)

**Platform notes:** On **macOS**, CPU affinity is not supported, so the load may be distributed across cores. Use **exactly one core** with `--plot` for the live plot window and PNG (e.g. `-c 0 -l 0.5 -d 20 --plot`); with multiple cores, `--plot` is ignored.

## Docker

**Run from Docker Hub:**

```bash
docker run --rm gaetano/cpuloadgen -c 0 -l 0.2 -d 10
```

**Build locally** (uses the code in the current folder): `docker build -t cpuloadgen .`

The image does not include `matplotlib`, so `--plot` is not available in the container. A Docker CPU limit (`--cpus`) caps the load that can be reached.

## Examples

1. **20% load on core 0 for 20 seconds:**

   ```bash
   ./cpu_load_generator.py -l 0.2 -d 20 -c 0
   ```

2. **65% load on cores 0, 1 and 5, until interrupted (Ctrl-C):**

   ```bash
   ./cpu_load_generator.py -l 0.65 -c 0 1 5
   ```

   Repeating the option works too: `-c 0 -c 1 -c 5`.

3. **55% load on core 0, 12% on core 3, until interrupted:**

   ```bash
   ./cpu_load_generator.py -c 0 3 -l 0.55 0.12
   ```

   Loads are matched to cores in the order given.

4. **12% load on core 0 for 20.5 seconds, with a plot saved as PNG:**

   ```bash
   ./cpu_load_generator.py -l 0.12 -c 0 -d 20.5 --plot
   ```

5. **Example graph of CPU load (50% target on core 0):**

   ![Example - 50% load on CPU core 0](50%25-Target-Load.png)

## Tests

Automated tests: `pip install -r requirements-dev.txt`, then `python -m pytest`.

Test and identification scripts live in `tests/` (see `tests/README.md`). Expected output from the PID script after CPU identification:

   ![Expected output from the PID script after CPU identification](tests/PID_Actuation.png)
