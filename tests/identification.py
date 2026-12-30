#!/usr/bin/env python

#Authors: Gaetano Carlucci
#         Giuseppe Cofano


import json
import matplotlib.pyplot as plt

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')

from utils.monitor import MonitorThread
from utils.open_loop_actuator import OpenLoopActuator

period = 0.05 

def cpu_model(cpu_target):
    cpu_time = cpu_target * period
    sleep_time = period - cpu_time
    return sleep_time
 
if __name__ == "__main__":
    cpu_sequence = [0.1, 0.8, 0.30, 0.70, 0.40, 0.10, 0.20, 0.60, 0.20, 0.70]
    ######################################################
    #             IDENTIFICATION TEST                    #
    ######################################################
    # testing activities
    # this test aims at characterizing the CPU
    testing = 1
    dynamics_plot_online = 0
    if testing == 1:
    
        sleep_time_test = [ cpu_model(x) for x in cpu_sequence]

        data = {"x":[], "y":[]}
        for sleep_time in sleep_time_test:
            monitor = MonitorThread(0, 0.1)
            monitor.set_sleep_time_target(sleep_time)
            monitor.start()

            actuator = OpenLoopActuator(monitor, 10, 0, dynamics_plot_online)
            actuator.set_sleep_time(sleep_time)
            actuator.run()

            monitor.stop()
            dynamics = monitor.get_dynamics()
            actuator.close()
            monitor.join()

            data['x'].append(sleep_time)
            data['y'].append(sum(dynamics['cpu']) / float(len(dynamics['cpu'])))

            if not dynamics_plot_online:
                plt.figure()
                plt.plot(dynamics['time'], dynamics['cpu'])
                plt.ylabel('CPU Load (%)')
                plt.xlabel('Time [ms]')
                plt.title('Dynamics_sleep_time_%fs.png' % (sleep_time))
                plt.grid(True)
                plt.savefig('Dynamics_sleep_time_%fs.png' % (sleep_time),dpi=100)
                plt.close()
        
        with open('scatter_plot_data', 'w') as outfile:
            json.dump(data, outfile)
    else:
        with open('scatter_plot_data', 'r') as outfile:
            data = json.load(outfile)

    plt.figure()

    plt.scatter(data['x'], data['y'])
    plt.ylabel('CPU Load (%)')
    plt.xlabel('Sleep Time [ms]')
    plt.grid(True)
    plt.savefig("Scatter_plot2.png",dpi=100)
    plt.show()

    cpu_time = [ (period*x) for x in cpu_sequence]
    plt.scatter(cpu_time, data['y'])
    plt.ylabel('CPU Load (%)')
    plt.xlabel('CPU fraction Time [ms]')
    plt.grid(True)
    plt.savefig("Scatter_plot.png",dpi=100)
    plt.show()
