"""Load generation shared by the open-loop and closed-loop actuators."""
import time


def generate_load(period, sleep_time):
    """Burn CPU for (period - sleep_time), then sleep for sleep_time to reach target load."""
    busy_until = time.perf_counter() + period - sleep_time
    value = 213123
    while time.perf_counter() < busy_until:
        _ = value * value  # generates some load: the clock sets how much
    time.sleep(sleep_time)
