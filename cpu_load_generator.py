#!/usr/bin/env python
"""Generate a fixed CPU load on one or more cores using a PI controller."""

# Authors: Gaetano Carlucci
#         Giuseppe Cofano
# Python3 port: Manuel Olguín
import argparse
import importlib.util
import multiprocessing
import os
import signal
import sys
import threading

import psutil

from utils.ClosedLoopActuator import ClosedLoopActuator, \
    PlottingClosedLoopActuator
from utils.Controller import ControllerThread
from utils.Monitor import MonitorThread


def _available_cores():
    """Return list of available CPU core indices. Works on Linux, macOS, and Windows."""
    try:
        p = psutil.Process(os.getpid())
        return list(p.cpu_affinity())
    except (AttributeError, psutil.AccessDenied):
        return list(range(psutil.cpu_count()))


def _set_cpu_affinity(core_id):
    """Pin process to a CPU core if the platform supports it (Linux, Windows). No-op on macOS."""
    try:
        process = psutil.Process(os.getpid())
        process.cpu_affinity([core_id])
    except (AttributeError, psutil.AccessDenied):
        pass


class ShutdownException(Exception):
    """Raised on SIGINT/SIGTERM to trigger graceful shutdown of load generation."""


def _sig_handler(*_args):
    # One-shot: a second signal must not interrupt the cleanup
    _set_signal_handlers(signal.SIG_IGN)
    raise ShutdownException()


def _set_signal_handlers(handler):
    """Install the same handler for SIGINT and SIGTERM."""
    signal.signal(signal.SIGINT, handler)
    signal.signal(signal.SIGTERM, handler)


def load_core(target_core, target_load,
              duration_seconds=-1, plot=False,
              sampling_interval=0.1):
    """Run the PI-controlled load generator on a single CPU core."""
    if duration_seconds >= 0:
        print(f'Loading core {target_core} ({target_load * 100.0:0>5.2f}%) for '
              f'{duration_seconds} seconds.')
    else:
        print(f'Loading core {target_core} ({target_load * 100.0:0>5.2f}%) '
              f'until interrupted.')

    if sampling_interval <= 0:
        raise ValueError('Sampling interval must be positive.')
    # Lock this process to the target core (no-op on macOS; load still applied)
    _set_cpu_affinity(target_core)

    monitor = MonitorThread(target_core, sampling_interval)
    control = ControllerThread(sampling_interval)
    control.set_cpu_target(target_load)

    # polymorphism for plotting
    if plot:
        actuator = PlottingClosedLoopActuator(control, monitor,
                                              duration_seconds, target_core)
    else:
        actuator = ClosedLoopActuator(control, monitor,
                                      duration_seconds, target_core)

    try:
        _set_signal_handlers(_sig_handler)
        monitor.start()
        control.start()

        actuator.run()

    except ShutdownException:
        pass

    finally:
        # shutting down, so ignore any signals
        _set_signal_handlers(signal.SIG_IGN)

        actuator.close()

        monitor.stop()
        control.stop()

        for thread in (monitor, control):
            if thread.is_alive():
                thread.join()


def _pair_cores_and_loads(core, cpu_load):
    """Return a list of (core, load) pairs, in the given order and without duplicates."""
    if len(cpu_load) == 1:
        cpu_load = cpu_load * len(core)
    elif len(cpu_load) != len(core):
        sys.exit('Number of cores and loads must match when specifying multiple loads.')

    pairs = {}
    for c, load in zip(core, cpu_load):
        if pairs.setdefault(c, load) != load:
            sys.exit(f'Core {c} was given two different loads: {pairs[c]} and {load}')
    return list(pairs.items())


def _parse_args(argv=None):
    """Parse command-line arguments. Exits on validation errors."""
    available = _available_cores()
    p = argparse.ArgumentParser(
        description='Generate a fixed CPU load on one or more cores (PI controller).'
    )
    p.add_argument(
        '--core', '-c', type=int, nargs='+', action='extend',
        metavar='N',
        help='CPU core(s) to load, as -c 0 1 or -c 0 -c 1 '
             f'(default: all: {available})'
    )
    p.add_argument(
        '--cpu_load', '-l', type=float, nargs='+', action='extend',
        metavar='L',
        help='Target load per core in [0, 1]; one value for all cores (default: 0.2)'
    )
    p.add_argument(
        '--duration', '-d', type=float, default=-1,
        help='Duration in seconds; negative = until SIGINT/SIGTERM (default: -1)'
    )
    p.add_argument(
        '--plot', '-p', action='store_true',
        help='Plot CPU load and save a PNG (single core, fixed duration '
             'only; requires matplotlib)'
    )
    p.add_argument(
        '--sampling_interval', '-s', type=float, default=0.1,
        help='PI controller sampling interval in seconds (default: 0.1)'
    )
    args = p.parse_args(argv)

    core = args.core if args.core else available
    cpu_load = args.cpu_load if args.cpu_load else [0.2]

    for v in core:
        if v not in available:
            sys.exit(f'Target core {v} is not in available cores: {available}')
    for v in cpu_load:
        if not 0. <= v <= 1.:
            sys.exit(f'CPU load {v} out of range [0, 1]')
    if args.sampling_interval <= 0:
        sys.exit(f'Sampling interval must be positive ({args.sampling_interval})')
    if args.plot and args.duration < 0:
        sys.exit('Plot option requires a fixed duration (use -d SECONDS).')
    pairs = _pair_cores_and_loads(core, cpu_load)

    # Plot only makes sense for a single core; ignore -p when running on multiple/all cores
    plot = args.plot
    if plot and len(pairs) > 1:
        print('Plot disabled when using multiple cores (use -c 0 for single-core plot).')
        plot = False
    if plot and importlib.util.find_spec('matplotlib') is None:
        sys.exit('--plot requires matplotlib: pip install -r requirements-plot.txt')

    return pairs, args.duration, plot, args.sampling_interval


def _exit_with_parent():
    """Terminate this worker as soon as the parent process dies, even if it was killed."""
    multiprocessing.parent_process().join()
    os._exit(1)


def _worker(*args):
    """Process entry point: load one core until done, stopped, or orphaned."""
    threading.Thread(target=_exit_with_parent, daemon=True).start()
    try:
        load_core(*args)
    except ShutdownException:
        pass  # stopped before the load started


def _run_workers(pairs, duration, sampling_interval):
    """Run one process per core and stop them all on SIGINT/SIGTERM. Returns the exit code."""
    workers = [
        multiprocessing.Process(target=_worker, daemon=True,
                                args=(core, load, duration, False, sampling_interval))
        for core, load in pairs
    ]
    try:
        _set_signal_handlers(_sig_handler)
        for w in workers:
            w.start()
        # Poll, so that signals are handled on Windows too and a crash stops the run
        while alive := [w for w in workers if w.is_alive()]:
            if any(w.exitcode for w in workers):
                break
            alive[0].join(0.5)
        return 1 if any(w.exitcode for w in workers) else 0

    except ShutdownException:
        return 0

    finally:
        _set_signal_handlers(signal.SIG_IGN)
        started = [w for w in workers if w.pid is not None]
        for w in started:
            w.terminate()
        for w in started:
            w.join(5)
            if w.is_alive():
                w.kill()
                w.join()


def _main() -> int:
    """Entry point: parse CLI, then run load on selected core(s)."""
    pairs, duration, plot, sampling_interval = _parse_args()

    # Single core + plot: run in main process so the live plot window works
    if plot:
        core, load = pairs[0]
        load_core(core, load, duration, plot, sampling_interval)
        return 0

    return _run_workers(pairs, duration, sampling_interval)


if __name__ == '__main__':
    sys.exit(_main())
