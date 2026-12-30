# Authors: Gaetano Carlucci
#         Giuseppe Cofano
import time

from utils.controller import ACTUATION_PERIOD
from utils.load import generate_load

STEP_DURATION = 4  # seconds spent on each target by run_sequence()


class ClosedLoopActuator:
    """Generates CPU load by tuning sleep time via a closed-loop controller."""

    def __init__(self, controller, monitor, duration, cpu_core):
        self.controller = controller
        self.monitor = monitor
        self.duration = duration
        self.cpu_core = cpu_core
        self.period = ACTUATION_PERIOD  # in seconds
        self.start_time = time.perf_counter()
        self.controller.set_cpu(self.monitor.get_cpu_load())

    def send_plot_sample(self):
        """Send a sample to the plot (no-op unless plotting is enabled)."""

    def close(self):
        """Release resources (no-op unless plotting is enabled)."""

    def run(self):
        """Run the closed loop until duration elapses or indefinitely if duration < 0."""
        while self.duration < 0 or time.perf_counter() - self.start_time <= self.duration:
            self._run_period()

    def run_sequence(self, sequence):
        """Run a sequence of target CPU loads. Used only by the test scripts."""
        for cpu_target in sequence:
            step_end = time.perf_counter() + STEP_DURATION
            self.controller.set_cpu_target(cpu_target)
            self.monitor.set_cpu_target(cpu_target)
            while time.perf_counter() < step_end:
                self.monitor.set_sleep_time(self._run_period())

    def _run_period(self):
        """Run one actuation period and return its sleep time."""
        self.controller.set_cpu(self.monitor.get_cpu_load())
        sleep_time = self.controller.get_sleep_time()
        generate_load(self.period, sleep_time)
        self.send_plot_sample()
        return sleep_time


class PlottingClosedLoopActuator(ClosedLoopActuator):
    """Closed-loop actuator that also plots CPU load in real time.

    Uses polymorphism to avoid if-branches that would add uncontrolled CPU load.
    """

    PLOT_INTERVAL = 0.2

    def __init__(self, controller, monitor, duration, cpu_core):
        super().__init__(controller, monitor, duration, cpu_core)
        # Imported here so that matplotlib is only needed when plotting
        from utils.plot import RealTimePlot

        self.last_plot_time = time.perf_counter()
        self.graph = RealTimePlot(duration, cpu_core, controller.get_cpu_target() * 100)

    def send_plot_sample(self):
        """Send current CPU and target to the plot at most every PLOT_INTERVAL seconds."""
        if time.perf_counter() - self.last_plot_time > self.PLOT_INTERVAL:
            self.graph.plot_sample(self.controller.get_cpu(),
                                   self.controller.get_cpu_target() * 100)
            self.last_plot_time = time.perf_counter()

    def close(self):
        """Close the real-time plot and save the figure to PNG."""
        self.graph.close()
