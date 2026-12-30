# Authors: Gaetano Carlucci
#         Giuseppe Cofano
import multiprocessing
import os
import time

import matplotlib

# In child processes (e.g. multiprocessing on macOS) GUI backends often fail:
# set Agg before importing pyplot so the window is not used.
IN_MAIN_PROCESS = multiprocessing.current_process().name == 'MainProcess'
if not IN_MAIN_PROCESS:
    matplotlib.use('Agg')

import matplotlib.pyplot as plt  # noqa: E402


class RealTimePlot:
    """Plots the CPU load."""

    def __init__(self, duration, cpu_core, target):
        self.cpu_core = cpu_core
        self.target = target
        self.times = [0]
        self.loads = [0]
        self.targets = [0]

        plt.figure()
        plt.axis([0, duration, 0, 100])
        if IN_MAIN_PROCESS:
            plt.ion()
            plt.show()
        plt.xlabel('Time(sec)')
        plt.ylabel('%')
        self.load_line, = plt.plot(self.loads)
        self.target_line, = plt.plot(self.targets)

        load_label = f'CPU [{cpu_core}] Load'
        if target != 0:
            plt.legend([self.target_line, self.load_line], ['Target CPU', load_label], ncol=2)
        else:
            plt.legend([self.load_line], [load_label], ncol=1)
        plt.grid(True)
        self.start_time = time.perf_counter()

    def plot_sample(self, load, target):
        self.times.append(time.perf_counter() - self.start_time)
        self.loads.append(load)
        self.load_line.set_data(self.times, self.loads)
        if target != 0:
            self.targets.append(target)
            self.target_line.set_data(self.times, self.targets)
        plt.draw()
        if IN_MAIN_PROCESS:
            plt.pause(0.01)  # let the window update in real time

    def close(self):
        if self.target != 0:
            name = f'{round(self.target)}%-Target-Load-CPU{self.cpu_core}.png'
            plt.savefig(name, dpi=100)
            print(f'Plot saved to: {os.path.abspath(name)}')
        plt.close()
