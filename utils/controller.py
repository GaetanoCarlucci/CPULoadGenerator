# Authors: Gaetano Carlucci
#         Giuseppe Cofano
import time
from threading import Event, Lock, Thread

# Actuation period in seconds, shared by the controller and the actuators:
# the controller output (busy time) is only meaningful relative to it.
ACTUATION_PERIOD = 0.05

# Default PI gains, tuned with step-response tests (20% -> 80% -> 30%) at a
# 0.1 s sampling interval on Linux and macOS.
DEFAULT_KI = 0.1
DEFAULT_KP = 0.02


class ControllerThread(Thread):
    """Controls the CPU status."""

    def __init__(self, interval, ki=None, kp=None):
        super().__init__()
        self.shutdown_flag = Event()
        self.lock = Lock()  # synchronization

        # ControllerThread has to have the same sampling interval as MonitorThread
        self.sampling_interval = interval
        self.period = ACTUATION_PERIOD
        self.ki = DEFAULT_KI if ki is None else ki  # integral constant of the PI regulator
        self.kp = DEFAULT_KP if kp is None else kp  # proportional constant of the PI regulator

        self.alpha = 0.2  # filter coefficient
        self.cpu = 0  # current CPU load (0-100) returned from the Monitor thread
        self.cpu_target = 0.2  # target CPU load (0-1)
        self.sleep_time = 0.02  # controller output: sleep time to achieve the requested CPU load

        self.integral_error = 0
        self.last_update = time.perf_counter()  # last sampled time

    def stop(self):
        self.shutdown_flag.set()

    def get_sleep_time(self):
        with self.lock:
            return self.sleep_time

    def set_sleep_time(self, sleep_time):
        with self.lock:
            self.sleep_time = sleep_time

    def get_cpu_target(self):
        with self.lock:
            return self.cpu_target

    def set_cpu_target(self, cpu_target):
        with self.lock:
            self.cpu_target = cpu_target

    def get_cpu(self):
        with self.lock:
            return self.cpu

    def set_cpu(self, cpu):
        """First order filter on the measurement samples."""
        with self.lock:
            self.cpu = self.alpha * cpu + (1 - self.alpha) * self.cpu

    def run(self):
        while not self.shutdown_flag.is_set():
            time.sleep(self.sampling_interval)
            self._update()

    def _update(self):
        """Compute the error and update the sleep time (PI regulator)."""
        with self.lock:
            error = self.cpu_target - self.cpu / 100

        now = time.perf_counter()
        error_step = error * (now - self.last_update)
        self.last_update = now

        self.integral_error += error_step
        busy_time = self.kp * error + self.ki * self.integral_error

        # anti wind up control
        if not 0 <= busy_time <= self.period:
            busy_time = min(max(busy_time, 0), self.period)
            self.integral_error -= error_step

        self.set_sleep_time(self.period - busy_time)
