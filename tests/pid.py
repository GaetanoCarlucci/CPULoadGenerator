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
from utils.controller import ControllerThread
from utils.closed_loop_actuator import ClosedLoopActuator, PlottingClosedLoopActuator

if __name__ == "__main__":

    ######################################################
    #             PID TEST                               #
    ######################################################
    # testing activities
    # this test aims at characterizing the CPU
    testing = 1
    dynamics_plot_online = 0
    available_cores = _available_cores()
    core = available_cores[0]

    if testing == 1:
        cpu_sequence = [0.8, 0.1, 0.30, 0.70, 0.40, 0.10, 0.20, 0.60, 0.20, 0.70]
        #cpu_sequence = [0.8, 0.1]
        step_period = 4

        control = ControllerThread(0.1)
        monitor = MonitorThread(core, 0.1)
        # Use PlottingClosedLoopActuator to see real-time plot; use ClosedLoopActuator for no plot
        actuator_cls = PlottingClosedLoopActuator if dynamics_plot_online else ClosedLoopActuator
        actuator = actuator_cls(control, monitor, len(cpu_sequence) *
                                step_period, core)

        monitor.start()
        control.start()
        actuator.run_sequence(cpu_sequence)

        actuator.close()
        monitor.stop()
        control.stop()
        dynamics = monitor.get_dynamics()

        monitor.join()
        control.join()

        step_period = 4

        with open('pid_data', 'w') as outfile:
            json.dump(dynamics, outfile)
    else:
        with open('pid_data', 'r') as outfile:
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
    cpu_input = [ 100*(x) for x in dynamics['cpu_target']]
    ax2.plot(dynamics['time'], cpu_input, 'r-')
    ax2.grid(True)
    ax2.set_ylim([0, 100])
    for tl in ax2.get_yticklabels():
        tl.set_color('r')
    plt.savefig('PID.png', dpi=100)
    plt.close()

    plt.figure()
    plt.plot(dynamics['time'], dynamics['sleep_time'])
    plt.ylabel('PID Actuation - sleep_time (sec)')
    plt.xlabel('Time [ms]')
    plt.title('PID Actuation')
    plt.grid(True)
    plt.savefig('PID Actuation.png',dpi=100)
    plt.close()
