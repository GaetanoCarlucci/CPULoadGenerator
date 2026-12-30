#!/usr/bin/env python

#Authors: Gaetano Carlucci
#         Giuseppe Cofano


import json
import matplotlib.pyplot as plt

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')

from cpu_load_generator import _available_cores
from utils.monitor import MonitorThread
from utils.open_loop_actuator import OpenLoopActuator

period = 0.05  # actuation period in seconds

def cpu_model(cpu_target):
    cpu_time = cpu_target * period
    sleep_time = period - cpu_time
    return sleep_time

def inverse_cpu_model(sleep_time):
    cpu_model = period - sleep_time
    cpu_load =  cpu_model/period
    return cpu_load

if __name__ == "__main__":

    ######################################################
    #             FEEDFORWARD TEST                    #
    ######################################################
    # testing activities
    # this test aims at characterizing the CPU
    testing = 1
    dynamics_plot_online = 0
    available_cores = _available_cores()
    core = available_cores[0]

    if testing == 1:
        sleep_time_sequence = [0.001, 0.005, 0.01, 0.02, 0.03, 0.08, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5]
        cpu_sequence = [0.1, 0.8, 0.30, 0.70, 0.40, 0.10, 0.20, 0.60, 0.20, 0.70]
        #cpu_sequence = [ 0.80]
        #sleep_time_sequence = [0.001,  0.02]
        sleep_time_sequence = [ cpu_model(x) for x in cpu_sequence]
        step_period = 4
        monitor = MonitorThread(core, 0.1)
        actuator = OpenLoopActuator(monitor, len(sleep_time_sequence) *
                                    step_period, core, dynamics_plot_online)
        monitor.start()
        actuator.run_sequence(sleep_time_sequence)

        monitor.stop()
        dynamics =  monitor.get_dynamics()
        actuator.close()
        monitor.join()

        with open('feed_forward_data', 'w') as outfile:
            json.dump(dynamics, outfile)
    else:
        with open('feed_forward_data', 'r') as outfile:
            dynamics = json.load(outfile)

    plt.figure()
    fig, ax1 = plt.subplots()
    ax1.set_ylabel('CPU Load (%)', color='b')
    ax1.plot(dynamics['time'], dynamics['cpu'], 'b-')
    ax1.set_xlabel('Time [ms]')
    ax1.grid(True)
    ax1.set_ylim([0, 100])
    for tl in ax1.get_yticklabels():
        tl.set_color('b')

    ax2 = plt.twinx()
    ax2.set_ylabel('Input Load', color='r')
    cpu_input = [ 100*inverse_cpu_model(x) for x in dynamics['sleep_time_target']]
    ax2.plot(dynamics['time'], cpu_input, 'r-')
    ax2.grid(True)
    ax2.set_ylim([0, 100])
    for tl in ax2.get_yticklabels():
        tl.set_color('r')
    plt.savefig('FeedForward.png', dpi=100)
    plt.close()
