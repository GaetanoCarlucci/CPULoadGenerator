# Authors: Gaetano Carlucci
#         Giuseppe Cofano

from threading import Thread, Event, RLock
import time

# Actuation period in seconds, shared by the controller and the actuators:
# the controller output (busy time) is only meaningful relative to it.
ACTUATION_PERIOD = 0.05

# Default PI gains, tuned with step-response tests (20% -> 80% -> 30%) at a
# 0.1 s sampling interval on Linux and macOS.
DEFAULT_KI = 0.1
DEFAULT_KP = 0.02


class ControllerThread(Thread):
    """
        Controls the CPU status
    """

    def __init__(self, interval, ki=None, kp=None):
        # synchronization
        self.shutdown_flag = Event()
        self.sleep_lock = RLock()
        self.cpu_lock = RLock()
        self.target_lock = RLock()

        self.running = 1  # thread status
        self.sampling_interval = interval
        self.period = ACTUATION_PERIOD
        self.sleepTime = 0.02  # this is controller output: determines the
        # sleep time to achieve the requested CPU load
        self.alpha = 0.2  # filter coefficient
        self.CT = 0.20  # target CPU load should be provided as input 
        self.cpu = 0  # current CPU load returned from the Monitor thread
        self.cpuPeriod = 0.03
        # integral and proportional constants of the PI regulator
        self.ki = DEFAULT_KI if ki is None else ki
        self.kp = DEFAULT_KP if kp is None else kp
        self.int_err = 0  # integral error
        self.last_ts = time.time()  # last sampled time
        self.err = 0
        super(ControllerThread, self).__init__()

    def stop(self):
        self.shutdown_flag.set()

    def get_sleep_time(self):
        with self.sleep_lock:
            return self.sleepTime

    def set_sleep_time(self, sleep_time):
        with self.sleep_lock:
            self.sleepTime = sleep_time

    def get_cpu_target(self):
        with self.target_lock:
            return self.CT

    def set_cpu_target(self, CT):
        with self.target_lock:
            self.CT = CT

    def set_cpu(self, cpu):
        with self.cpu_lock:
            self.cpu = self.alpha * cpu + (
                    1 - self.alpha) * self.cpu
            # first order filter on the
            # measurement samples

    def get_cpu(self):
        with self.cpu_lock:
            return self.cpu

    def run(self):
        def cpu_model(cpu_period):
            sleep_time = self.period - cpu_period
            return sleep_time

        while not self.shutdown_flag.is_set():
            # ControllerThread has to have the same sampling interval as
            # MonitorThread
            time.sleep(self.sampling_interval)

            # get all variables
            with self.target_lock, self.cpu_lock:
                CT = self.CT
                cpu = self.cpu

            self.err = CT - cpu * 0.01  # computes the proportional
            #  error
            ts = time.time()

            samp_int = ts - self.last_ts  # sample interval
            self.int_err = self.int_err + self.err * samp_int  # computes the
            #  integral error
            self.last_ts = ts
            self.cpuPeriod = self.kp * self.err + self.ki * self.int_err

            # anti wind up control
            if self.cpuPeriod < 0:
                self.cpuPeriod = 0
                self.int_err = self.int_err - self.err * samp_int
            if self.cpuPeriod > self.period:
                self.cpuPeriod = self.period
                self.int_err = self.int_err - self.err * samp_int

            self.set_sleep_time(cpu_model(self.cpuPeriod))
