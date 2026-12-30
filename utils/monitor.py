# Authors: Gaetano Carlucci
#         Giuseppe Cofano
import time
from threading import Event, Lock, Thread

import psutil


class MonitorThread(Thread):
    """Monitors the CPU status."""

    def __init__(self, cpu_core, interval):
        super().__init__()
        self.shutdown_flag = Event()
        self.lock = Lock()  # synchronization

        self.cpu_core = cpu_core
        self.sampling_interval = interval
        self.cpu = 0.5  # cpu load measurement sample

        # recorded with the measurements, set by the test scripts
        self.sleep_time = 0.03
        self.sleep_time_target = 0.03
        self.cpu_target = 0.5
        self.dynamics = {'time': [], 'cpu': [], 'sleep_time_target': [],
                         'cpu_target': [], 'sleep_time': []}

    def stop(self):
        self.shutdown_flag.set()

    def get_cpu_load(self):
        with self.lock:
            return self.cpu

    def set_cpu_load(self, load):
        with self.lock:
            self.cpu = load

    def set_sleep_time(self, sleep_time):
        self.sleep_time = sleep_time

    def set_sleep_time_target(self, sleep_time_target):
        self.sleep_time_target = sleep_time_target

    def set_cpu_target(self, cpu_target):
        self.cpu_target = cpu_target

    def get_dynamics(self):
        return self.dynamics

    def run(self):
        start_time = time.perf_counter()
        process = psutil.Process()
        while not self.shutdown_flag.is_set():
            load = process.cpu_percent(self.sampling_interval)  # blocks for the interval
            self.set_cpu_load(load)

            self.dynamics['time'].append(time.perf_counter() - start_time)
            self.dynamics['cpu'].append(load)
            self.dynamics['sleep_time_target'].append(self.sleep_time_target)
            self.dynamics['sleep_time'].append(self.sleep_time)
            self.dynamics['cpu_target'].append(self.cpu_target)
