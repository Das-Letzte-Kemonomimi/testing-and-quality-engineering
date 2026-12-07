"""Task 4: Analog Output (AO) Signal Generator GUI (Sine & PWM).

Generates continuous sinusoidal or pulse-width-modulated (PWM) analog voltage
waveforms on NI myDAQ AO0 from a background worker thread, controlled via a
Tkinter interface with parameter validation.
"""

import threading
import time
import tkinter as tk
from tkinter import ttk

import nidaqmx
from nidaqmx.constants import AcquisitionType
from nidaqmx.stream_writers import AnalogSingleChannelWriter
import numpy as np


class SignalGenerator:
    """Threaded NI-DAQmx analog output waveform generator."""

    def __init__(self, channel: str = "myDAQ2/ao0") -> None:
        self.channel = channel
        self.sample_rate = 10000
        self.signal_type = "sine"  # "sine" or "pwm"
        self.frequency = 1.0       # Hz
        self.amplitude = 1.0       # V
        self.duty_cycle = 50.0     # % (PWM only)
        self.running = False
        self.thread: threading.Thread | None = None

    def _generate_sine(self, samples: int) -> np.ndarray:
        t = np.arange(samples) / self.sample_rate
        return self.amplitude * np.sin(2 * np.pi * self.frequency * t)

    def _generate_pwm(self, samples: int) -> np.ndarray:
        t = np.arange(samples) / self.sample_rate
        period = 1.0 / self.frequency
        pwm = ((t % period) < (self.duty_cycle / 100.0) * period).astype(float)
        return self.amplitude * pwm

    def _generation_loop(self) -> None:
        with nidaqmx.Task() as task:
            task.ao_channels.add_ao_voltage_chan(
                self.channel, min_val=-10.0, max_val=10.0
            )
            task.timing.cfg_samp_clk_timing(
                rate=self.sample_rate, sample_mode=AcquisitionType.CONTINUOUS
            )
            writer = AnalogSingleChannelWriter(task.out_stream, auto_start=True)
            samples_per_period = max(2, int(self.sample_rate / self.frequency))

            while self.running:
                if self.signal_type == "sine":
                    data = self._generate_sine(samples_per_period)
                elif self.signal_type == "pwm":
                    data = self._generate_pwm(samples_per_period)
                else:
                    data = np.zeros(samples_per_period)
                writer.write_many_sample(data)
                time.sleep(samples_per_period / self.sample_rate / 2)

    def start(self) -> None:
        """Start continuous waveform generation in a daemon thread."""
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self._generation_loop, daemon=True)
            self.thread.start()

    def stop(self) -> None:
        """Stop waveform generation and wait briefly for thread exit."""
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1)

    def set_parameters(
        self,
        signal_type: str,
        frequency: float,
        amplitude: float,
        duty_cycle: float = 50.0,
    ) -> None:
        self.signal_type = signal_type
        self.frequency = frequency
        self.amplitude = amplitude
        self.duty_cycle = duty_cycle


class GeneratorApp(tk.Tk):
    """Tkinter GUI for configuring and toggling AO waveform output."""

    def __init__(self) -> None:
        super().__init__()
        self.title("AO Signal Generator (myDAQ)")
        self.geometry("400x320")
        self.generator = SignalGenerator()
        self.create_widgets()

    def create_widgets(self) -> None:
        main = ttk.Frame(self)
        main.pack(padx=15, pady=15, fill=tk.BOTH, expand=True)

        ttk.Label(main, text="Signal type:").grid(row=0, column=0, sticky=tk.W)
        self.signal_type = ttk.Combobox(
            main, values=["sine", "pwm"], state="readonly", width=10
        )
        self.signal_type.set("sine")
        self.signal_type.grid(row=0, column=1, pady=5, sticky=tk.W)
        self.signal_type.bind("<<ComboboxSelected>>", self.toggle_pwm_entry)

        ttk.Label(main, text="Frequency [Hz]:").grid(row=1, column=0, sticky=tk.W)
        self.freq_entry = ttk.Entry(main, width=10)
        self.freq_entry.insert(0, "1.0")
        self.freq_entry.grid(row=1, column=1, pady=5, sticky=tk.W)

        ttk.Label(main, text="Amplitude [V]:").grid(row=2, column=0, sticky=tk.W)
        self.amp_entry = ttk.Entry(main, width=10)
        self.amp_entry.insert(0, "1.0")
        self.amp_entry.grid(row=2, column=1, pady=5, sticky=tk.W)

        ttk.Label(main, text="Duty cycle [%]:").grid(row=3, column=0, sticky=tk.W)
        self.duty_entry = ttk.Entry(main, width=10)
        self.duty_entry.insert(0, "50.0")
        self.duty_entry.grid(row=3, column=1, pady=5, sticky=tk.W)

        self.start_btn = ttk.Button(main, text="Start", command=self.start)
        self.start_btn.grid(row=4, column=0, pady=12, sticky=tk.W + tk.E)
        self.stop_btn = ttk.Button(
            main, text="Stop", command=self.stop, state=tk.DISABLED
        )
        self.stop_btn.grid(row=4, column=1, pady=12, sticky=tk.W + tk.E)

        self.status = ttk.Label(main, text="Status: Inactive", foreground="gray")
        self.status.grid(row=5, column=0, columnspan=2, pady=10)

        self.toggle_pwm_entry()

    def toggle_pwm_entry(self, _event=None) -> None:
        state = tk.NORMAL if self.signal_type.get() == "pwm" else tk.DISABLED
        self.duty_entry.config(state=state)

    def start(self) -> None:
        try:
            typ = self.signal_type.get()
            freq = float(self.freq_entry.get())
            amp = float(self.amp_entry.get())
            duty = float(self.duty_entry.get()) if typ == "pwm" else 50.0

            if amp < 0 or amp > 10:
                self.status.config(text="Amplitude out of range (0–10 V)!", foreground="red")
                return
            if freq <= 0:
                self.status.config(text="Frequency must be > 0!", foreground="red")
                return
            if typ == "pwm" and (duty < 0 or duty > 100):
                self.status.config(text="Duty cycle must be 0–100%!", foreground="red")
                return

            self.generator.set_parameters(typ, freq, amp, duty)
            self.generator.start()
            self.status.config(text=f"Status: Generating ({typ})", foreground="green")
            self.start_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.NORMAL)
        except Exception as exc:
            self.status.config(text=f"Error: {exc}", foreground="red")

    def stop(self) -> None:
        self.generator.stop()
        self.status.config(text="Status: Stopped", foreground="gray")
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)


if __name__ == "__main__":
    app = GeneratorApp()
    app.mainloop()
