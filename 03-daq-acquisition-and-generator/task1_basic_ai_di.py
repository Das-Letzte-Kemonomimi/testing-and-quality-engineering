"""Task 1: Basic Analog Input (AI) and Digital Input (DI) Sampling.

Reads 50 sequential samples from NI myDAQ analog and digital input channels
at 0.5 s intervals and prints the measured values to stdout.
"""

import time

import nidaqmx


def read_analog_input(channel: str) -> float:
    """Acquire a single voltage sample from an NI-DAQmx analog input channel."""
    with nidaqmx.Task() as task:
        task.ai_channels.add_ai_chan(channel)
        return task.read()


def read_digital_input(channel: str) -> bool:
    """Acquire a single logic-level sample from an NI-DAQmx digital input line."""
    with nidaqmx.Task() as task:
        task.di_channels.add_di_chan(channel)
        return task.read()


if __name__ == "__main__":
    for i in range(50):
        ai_sample = read_analog_input("myDAQ2/ai0")
        di_sample = read_digital_input("myDAQ2/port0/line0")
        print(f"Sample {i + 1}: AI = {ai_sample} V, DI = {di_sample}")
        time.sleep(0.5)
