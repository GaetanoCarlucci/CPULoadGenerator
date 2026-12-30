"""Controller settings and end-to-end behaviour of the generated load."""
import os
import signal
import subprocess
import sys
import time

import psutil
import pytest

from utils.closed_loop_actuator import ClosedLoopActuator
from utils.controller import ControllerThread
from utils.monitor import MonitorThread

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
posix_only = pytest.mark.skipif(os.name != 'posix', reason='POSIX signals')


def start(*args):
    return subprocess.Popen([sys.executable, 'cpu_load_generator.py', *args], cwd=ROOT,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def busy_workers(process, count):
    """Wait until `count` child processes are generating load."""
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        # recursive: since Python 3.14 workers on Linux are started by a fork server
        children = psutil.Process(process.pid).children(recursive=True)
        busy = [c for c in children if sum(c.cpu_times()[:2]) > 0.3]
        if len(busy) == count:
            return busy
        time.sleep(0.1)
    process.kill()
    pytest.fail('workers did not start')


def test_controller_gains():
    assert ControllerThread(0.1, ki=0.5, kp=0.3).ki == 0.5
    assert ControllerThread(0.1, ki=0.5, kp=0.3).kp == 0.3
    assert ControllerThread(0.1, ki=0).ki == 0
    assert ControllerThread(0.1).ki > 0


def test_controller_and_actuator_share_the_period():
    controller = ControllerThread(0.1)
    actuator = ClosedLoopActuator(controller, MonitorThread(0, 0.1), 1, 0)
    assert controller.period == actuator.period


@pytest.mark.parametrize('target', [0.2, 0.7])
def test_average_load_follows_target(target):
    process = start('-c', '0', '-l', str(target))
    try:
        worker, = busy_workers(process, 1)
        time.sleep(3)
        t0, c0 = time.monotonic(), sum(worker.cpu_times()[:2])
        time.sleep(5)
        load = (sum(worker.cpu_times()[:2]) - c0) / (time.monotonic() - t0)
    finally:
        process.terminate()
        process.communicate(timeout=10)
    assert load == pytest.approx(target, abs=0.05)


@posix_only
@pytest.mark.parametrize('sig', [signal.SIGTERM, signal.SIGINT])
def test_signal_to_parent_stops_everything(sig):
    process = start('-c', '0', '1', '-l', '0.3')
    workers = busy_workers(process, 2)
    process.send_signal(sig)
    output, _ = process.communicate(timeout=5)
    assert process.returncode == 0
    assert 'Traceback' not in output
    assert not any(w.is_running() for w in workers)


def test_workers_exit_when_parent_is_killed():
    process = start('-c', '0', '1', '-l', '0.3')
    workers = busy_workers(process, 2)
    process.kill()
    process.wait()
    _, alive = psutil.wait_procs(workers, timeout=5)
    for w in alive:
        w.kill()
    assert not alive


def test_runs_without_matplotlib():
    code = ("import sys; sys.modules['matplotlib'] = None; import cpu_load_generator as c; "
            "c.load_core(0, 0.2, 0.5)")
    subprocess.run([sys.executable, '-c', code], cwd=ROOT, check=True, timeout=20)
