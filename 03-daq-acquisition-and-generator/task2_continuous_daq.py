"""Task 2: Continuous Multi-Threaded Analog Input Acquisition Module.

Provides a thread-safe DAQAcquisition class that streams continuous analog
voltage samples into an internal buffer from a background worker thread.
"""

import threading
import time

import matplotlib.pyplot as plt
import nidaqmx
from nidaqmx.constants import AcquisitionType


class DAQAcquisition:
    """Threaded continuous AI reader with configurable channel, rate, and range."""

    def __init__(
        self,
        channel: str = "myDAQ2/ai0",
        sample_rate: int = 1000,
        min_val: float = -10.0,
        max_val: float = 10.0,
    ) -> None:
        self.channel = channel
        self.sample_rate = sample_rate
        self.min_val = min_val
        self.max_val = max_val
        self.task = None
        self.buffer: list[float] = []
        self.lock = threading.Lock()
        self.is_running = False
        self.thread: threading.Thread | None = None

    def _acquisition_loop(self) -> None:
        try:
            self.task = nidaqmx.Task()
            self.task.ai_channels.add_ai_voltage_chan(
                self.channel, min_val=self.min_val, max_val=self.max_val
            )
            self.task.timing.cfg_samp_clk_timing(
                rate=self.sample_rate, sample_mode=AcquisitionType.CONTINUOUS
            )
            self.task.start()

            while self.is_running:
                try:
                    data = self.task.read(
                        number_of_samples_per_channel=nidaqmx.constants.READ_ALL_AVAILABLE,
                        timeout=0.1,
                    )
                    with self.lock:
                        self.buffer.extend(data)
                except nidaqmx.DaqError as exc:
                    if exc.error_code == -200284:
                        print("No new samples available in buffer")
                    else:
                        print(f"DAQ error: {exc}")
                        break
                except Exception as exc:
                    print(f"Unexpected acquisition error: {exc}")
                    break
        finally:
            if self.task:
                self.task.stop()
                self.task.close()
                self.task = None

    def start(self) -> None:
        """Start background acquisition thread."""
        if not self.is_running:
            self.is_running = True
            self.thread = threading.Thread(target=self._acquisition_loop, daemon=True)
            self.thread.start()

    def stop(self) -> None:
        """Stop background acquisition and join worker thread."""
        self.is_running = False
        if self.thread and self.thread.is_alive():
            self.thread.join()

    def get_samples(self) -> list[float]:
        """Atomically drain and return all buffered samples."""
        with self.lock:
            samples = self.buffer.copy()
            self.buffer.clear()
        return samples


if __name__ == "__main__":
    daq = DAQAcquisition(
        channel="myDAQ2/ai0", sample_rate=1000, min_val=-10.0, max_val=10.0
    )
    daq.start()
    print("Data acquisition started... (Press Ctrl+C to stop)")

    try:
        while True:
            time.sleep(1)
            samples = daq.get_samples()
            print(f"Fetched {len(samples)} new samples")

            if samples:
                plt.clf()
                plt.plot(samples)
                plt.title("Live Signal Samples")
                plt.ylabel("Voltage [V]")
                plt.grid(True)
                plt.draw()
                plt.pause(0.01)
    except KeyboardInterrupt:
        print("\nStopping acquisition...")
    finally:
        daq.stop()
        plt.close()
