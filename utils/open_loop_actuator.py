# Authors: Gaetano Carlucci
#         Giuseppe Cofano
import time

from utils.controller import ACTUATION_PERIOD
from utils.load import generate_load

STEP_DURATION = 4  # seconds spent on each sleep time by run_sequence()


class OpenLoopActuator:
    """Generates CPU load with a fixed sleep time (open loop, no controller)."""

    def __init__(self, monitor, duration, cpu_core, plot):
        self.monitor = monitor
        self.duration = duration
        self.cpu_core = cpu_core
        self.period = ACTUATION_PERIOD  # in seconds
        self.sleep_time = 0.03
        self.graph = None
        if plot:
            # Imported here so that matplotlib is only needed when plotting
            from utils.plot import RealTimePlot
            self.graph = RealTimePlot(duration, cpu_core, 0)

    def set_sleep_time(self, sleep_time):
        self.sleep_time = sleep_time

    def close(self):
        """Close the plot if plotting was enabled."""
        if self.graph:
            self.graph.close()

    def run(self):
        """Run open-loop load generation for self.duration seconds."""
        end_time = time.perf_counter() + self.duration
        while time.perf_counter() < end_time:
            self._run_period(self.sleep_time)

    def run_sequence(self, sequence):
        """Run a sequence of sleep times. Used only by the test scripts."""
        for sleep_time in sequence:
            step_end = time.perf_counter() + STEP_DURATION
            self.monitor.set_sleep_time_target(sleep_time)
            while time.perf_counter() < step_end:
                self._run_period(sleep_time)

    def _run_period(self, sleep_time):
        """Run one actuation period, with sleep_time clamped to [0, period]."""
        generate_load(self.period, min(max(sleep_time, 0), self.period))
        if self.graph:
            self.graph.plot_sample(self.monitor.get_cpu_load(), 0)
