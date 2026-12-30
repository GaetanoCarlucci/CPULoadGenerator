---
layout: default
title: CPU Load Generator
---

# CPU Load Generator Project

Welcome to the CPU Load Generator project — a Python-based tool that generates a fixed CPU load for a finite or indefinite period on one or more CPU cores, using a **PI controller** (proportional–integral).

![PI Regulator Block Diagram](images/pi-regulator.png)

## Motivation

This project is ideal for:

- **Performance Testing**  
- **Resource Allocation Optimization**  
- **Benchmarking**  
- **Education & Training**  
- **Thermal & Power Analysis**

## Architecture

The system consists of:

- **CPU Target Load**
- **Monitor Thread** for actual CPU usage measurement
- **Controller Thread** (PI regulator)
- **Actuator** adjusting sleep time for control
- **Disturbances** (e.g., other processes)

## Monitor Thread

Uses `psutil` to sample the **current process** CPU usage (per core when affinity is set):
```python
p = psutil.Process(os.getpid())
sample = p.cpu_percent(sampling_interval)
```

The call blocks for the sampling interval, ensuring timing consistency.

## Controller Thread (PI Regulator)

Calculates a control signal (sleep time) to modulate load. If the error is positive (load too low), it **reduces sleep** to increase load, and vice versa. Tuned experimentally with `kp` and `ki`.

## Actuator

The actuator applies the controller output by alternating CPU-bound work and sleep. Less sleep ⇒ higher load. The load is set by the clock: the operation itself only keeps the CPU busy.

```python
def generate_load(period, sleep_time):
    busy_until = time.perf_counter() + period - sleep_time
    value = 213123
    while time.perf_counter() < busy_until:
        _ = value * value
    time.sleep(sleep_time)
```

## Results

The figure below shows the controller maintaining 50% CPU load.

![50% Target CPU Load](images/50-target-load.png)

**Supported platforms:** Linux, macOS, and Windows (see [README](https://github.com/GaetanoCarlucci/CPULoadGenerator#readme) for setup). Use `--plot` to show the load curve and save a PNG.

## Resources

- [Source Code on GitHub](https://github.com/GaetanoCarlucci/CPULoadGenerator)
- [Original Article](https://www.gaetanocarlucci.com/posts/cpu-load-generator)

---

Thanks for checking out this project! Feel free to contribute or raise issues on the repository.
