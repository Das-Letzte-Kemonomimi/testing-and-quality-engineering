"""Task 3: Real-Time DAQ Control System GUI with Rolling Window & Limit Checks.

Tkinter application integrating continuous AI/DI acquisition, rolling time-window
plotting, pass/fail limit monitoring, automated CSV logging with timestamps, and
an optional cyclic auto-measurement mode.
"""

from collections import deque
import csv
import datetime
import threading
import time
import tkinter as tk
from tkinter import ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import nidaqmx
from nidaqmx.constants import AcquisitionType


class DAQAcquisition:
    """Thread-safe rolling-buffer acquisition engine for AI and DI channels."""

    def __init__(self) -> None:
        self.channel_ai = "myDAQ3/ai0"
        self.channel_di = "myDAQ3/port0/line0"
        self.sample_rate = 1000
        self.min_val = -10.0
        self.max_val = 10.0
        self.input_mode = "AI"
        self.task = None
        self.buffer: deque[tuple[float, float]] = deque(maxlen=10000)
        self.lock = threading.Lock()
        self.is_running = False
        self.start_time: float | None = None
        self.thread: threading.Thread | None = None

    def _acquisition_loop(self) -> None:
        try:
            with nidaqmx.Task() as self.task:
                if self.input_mode == "AI":
                    self.task.ai_channels.add_ai_voltage_chan(
                        self.channel_ai, min_val=self.min_val, max_val=self.max_val
                    )
                    self.task.timing.cfg_samp_clk_timing(
                        rate=self.sample_rate, sample_mode=AcquisitionType.CONTINUOUS
                    )
                else:
                    self.task.di_channels.add_di_chan(self.channel_di)

                self.task.start()
                self.start_time = time.time()

                while self.is_running:
                    try:
                        if self.input_mode == "AI":
                            data = self.task.read(
                                number_of_samples_per_channel=nidaqmx.constants.READ_ALL_AVAILABLE,
                                timeout=0.1,
                            )
                        else:
                            data = [self.task.read()]

                        current_time = time.time() - self.start_time
                        with self.lock:
                            for value in data:
                                self.buffer.append((current_time, value))
                    except nidaqmx.DaqError as exc:
                        if exc.error_code == -200284:
                            continue
                        print(f"Read error: {exc}")
                        break
                    time.sleep(0.01)
        except Exception as exc:
            print(f"Configuration error: {exc}")
        finally:
            if self.task:
                self.task.stop()
                self.task = None

    def start(self) -> None:
        if not self.is_running:
            self.is_running = True
            self.buffer.clear()
            self.thread = threading.Thread(target=self._acquisition_loop, daemon=True)
            self.thread.start()

    def stop(self) -> None:
        self.is_running = False
        if self.thread and self.thread.is_alive():
            self.thread.join()

    def get_recent_samples(self, window_seconds: float = 10) -> tuple[list[float], list[float]]:
        """Return (timestamps, values) from the trailing window_seconds interval."""
        with self.lock:
            if not self.buffer:
                return [], []

            current_time = time.time() - self.start_time if self.start_time else 0.0
            cutoff_time = current_time - window_seconds
            recent_data = [(t, v) for t, v in self.buffer if t >= cutoff_time]

            if recent_data:
                return [t for t, _ in recent_data], [v for _, v in recent_data]
            return [], []

    def get_all_samples(self) -> list[tuple[float, float]]:
        """Return a snapshot of all samples currently stored in the rolling buffer."""
        with self.lock:
            return list(self.buffer)


class DAQApp(tk.Tk):
    """Tkinter GUI for live signal visualization, limit verification, and CSV export."""

    def __init__(self) -> None:
        super().__init__()
        self.title("DAQ Control System PRO - Rolling Window")
        self.geometry("1200x800")
        self.daq = DAQAcquisition()
        self.measurement_active = False
        self.auto_mode = False
        self.measurement_count = 0
        self.measurement_samples: list[tuple[float, float]] = []
        self.measurement_start_time = 0.0
        self.window_size = 10.0

        self.create_widgets()
        self.setup_plot()
        self.update_gui()

    def create_widgets(self) -> None:
        main_frame = ttk.Frame(self)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        control_frame = ttk.LabelFrame(main_frame, text="Configuration")
        control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=5)

        ttk.Label(control_frame, text="Input mode:").grid(row=0, column=0, sticky=tk.W)
        self.mode_var = tk.StringVar(value="AI")
        self.mode_menu = ttk.Combobox(
            control_frame, textvariable=self.mode_var, values=["AI", "DI"], state="readonly"
        )
        self.mode_menu.grid(row=0, column=1, pady=5)
        self.mode_menu.bind("<<ComboboxSelected>>", self.change_mode)

        ttk.Label(control_frame, text="Sample rate [Hz]:").grid(row=1, column=0, sticky=tk.W)
        self.sample_rate_entry = ttk.Entry(control_frame)
        self.sample_rate_entry.insert(0, "1000")
        self.sample_rate_entry.grid(row=1, column=1, pady=2)

        ttk.Label(control_frame, text="Range min [V]:").grid(row=2, column=0, sticky=tk.W)
        self.min_entry = ttk.Entry(control_frame)
        self.min_entry.insert(0, "-10.0")
        self.min_entry.grid(row=2, column=1, pady=2)

        ttk.Label(control_frame, text="Range max [V]:").grid(row=3, column=0, sticky=tk.W)
        self.max_entry = ttk.Entry(control_frame)
        self.max_entry.insert(0, "10.0")
        self.max_entry.grid(row=3, column=1, pady=2)

        ttk.Label(control_frame, text="Time window [s]:").grid(row=4, column=0, sticky=tk.W)
        self.window_entry = ttk.Entry(control_frame)
        self.window_entry.insert(0, "10")
        self.window_entry.grid(row=4, column=1, pady=2)

        ttk.Label(control_frame, text="Measurement time [s]:").grid(row=5, column=0, sticky=tk.W)
        self.measurement_time_entry = ttk.Entry(control_frame)
        self.measurement_time_entry.insert(0, "10")
        self.measurement_time_entry.grid(row=5, column=1, pady=2)

        ttk.Label(control_frame, text="Limit min:").grid(row=6, column=0, sticky=tk.W)
        self.min_limit_entry = ttk.Entry(control_frame)
        self.min_limit_entry.insert(0, "0.0")
        self.min_limit_entry.grid(row=6, column=1, pady=2)

        ttk.Label(control_frame, text="Limit max:").grid(row=7, column=0, sticky=tk.W)
        self.max_limit_entry = ttk.Entry(control_frame)
        self.max_limit_entry.insert(0, "5.0")
        self.max_limit_entry.grid(row=7, column=1, pady=2)

        ttk.Label(control_frame, text="Auto delay [s]:").grid(row=8, column=0, sticky=tk.W)
        self.auto_delay_entry = ttk.Entry(control_frame)
        self.auto_delay_entry.insert(0, "5")
        self.auto_delay_entry.grid(row=8, column=1, pady=2)

        self.start_acq_btn = ttk.Button(
            control_frame, text="Start Acquisition", command=self.start_acquisition
        )
        self.start_acq_btn.grid(row=9, column=0, columnspan=2, pady=5)

        self.stop_acq_btn = ttk.Button(
            control_frame,
            text="Stop Acquisition",
            command=self.stop_acquisition,
            state=tk.DISABLED,
        )
        self.stop_acq_btn.grid(row=10, column=0, columnspan=2, pady=5)

        self.start_meas_btn = ttk.Button(
            control_frame,
            text="Start Measurement",
            command=self.start_measurement,
            state=tk.DISABLED,
        )
        self.start_meas_btn.grid(row=11, column=0, columnspan=2, pady=5)

        self.stop_meas_btn = ttk.Button(
            control_frame,
            text="Stop Measurement",
            command=self.stop_measurement,
            state=tk.DISABLED,
        )
        self.stop_meas_btn.grid(row=12, column=0, columnspan=2, pady=5)

        self.auto_var = tk.BooleanVar()
        self.auto_check = ttk.Checkbutton(
            control_frame, text="Auto mode", variable=self.auto_var
        )
        self.auto_check.grid(row=13, column=0, columnspan=2, pady=5)

        status_frame = ttk.LabelFrame(main_frame, text="Status")
        status_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=5, pady=5)

        self.status_labels = {
            "acq": ttk.Label(status_frame, text="Acquisition: Inactive", foreground="red"),
            "meas": ttk.Label(status_frame, text="Measurement: Inactive", foreground="red"),
            "limits": ttk.Label(status_frame, text="Limits: N/A", foreground="gray"),
            "auto": ttk.Label(status_frame, text="Auto: Disabled", foreground="gray"),
            "value": ttk.Label(status_frame, text="Value: ---", foreground="black"),
        }
        for label in self.status_labels.values():
            label.pack(pady=5)

        self.plot_frame = ttk.Frame(main_frame)
        self.plot_frame.pack(fill=tk.BOTH, expand=True)

    def setup_plot(self) -> None:
        self.fig, self.ax = plt.subplots(figsize=(10, 6))
        self.ax.set_title("Real-Time Signal - Rolling Window")
        self.ax.set_xlabel("Time [s]")
        self.ax.set_ylabel("Voltage [V]")
        (self.line,) = self.ax.plot([], [], "b-", linewidth=1)
        self.ax.grid(True, alpha=0.3)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.plot_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def change_mode(self, _event=None) -> None:
        self.daq.input_mode = self.mode_var.get()
        self.ax.set_ylabel("Voltage [V]" if self.daq.input_mode == "AI" else "Logic State")
        self.canvas.draw_idle()

    def start_acquisition(self) -> None:
        try:
            self.daq.sample_rate = int(self.sample_rate_entry.get())
            self.daq.min_val = float(self.min_entry.get())
            self.daq.max_val = float(self.max_entry.get())
            self.window_size = float(self.window_entry.get())
        except ValueError:
            self.update_status("Invalid parameters!", "red", "acq")
            return

        self.daq.start()
        self.toggle_buttons(True)
        self.update_status("Acquisition active", "green", "acq")

    def stop_acquisition(self) -> None:
        self.daq.stop()
        self.toggle_buttons(False)
        self.update_status("Acquisition stopped", "black", "acq")

    def start_measurement(self) -> None:
        self.measurement_active = True
        self.measurement_start_time = time.time()
        self.measurement_samples = []
        self.toggle_measurement_buttons(True)
        self.update_status("Measuring...", "blue", "meas")

    def stop_measurement(self) -> None:
        self.measurement_active = False
        self.measurement_count += 1
        self.save_to_file()
        self.toggle_measurement_buttons(False)
        self.update_status("Measurement complete", "black", "meas")

        if self.auto_var.get():
            delay = int(self.auto_delay_entry.get())
            self.after(delay * 1000, self.start_measurement)
            self.update_status(f"Auto: Restart in {delay}s", "green", "auto")

    def save_to_file(self) -> None:
        samples = self.daq.get_all_samples()
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"measurement_{timestamp}.csv"
        with open(filename, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Time [s]", "Value [V]"])
            writer.writerows(samples)
        self.update_status(f"Saved: {filename}", "darkgreen", "acq")

    def toggle_buttons(self, acquiring: bool) -> None:
        self.start_acq_btn.config(state=tk.DISABLED if acquiring else tk.NORMAL)
        self.stop_acq_btn.config(state=tk.NORMAL if acquiring else tk.DISABLED)
        self.start_meas_btn.config(state=tk.NORMAL if acquiring else tk.DISABLED)

    def toggle_measurement_buttons(self, measuring: bool) -> None:
        self.start_meas_btn.config(state=tk.DISABLED if measuring else tk.NORMAL)
        self.stop_meas_btn.config(state=tk.NORMAL if measuring else tk.DISABLED)

    def update_status(self, message: str, color: str, label: str) -> None:
        self.status_labels[label].config(text=message, foreground=color)

    def update_gui(self) -> None:
        times, values = self.daq.get_recent_samples(self.window_size)

        if times and values:
            self.line.set_data(times, values)
            current_time = times[-1]
            self.ax.set_xlim(current_time - self.window_size, current_time)
            self.ax.set_ylim(self.daq.min_val - 1, self.daq.max_val + 1)

            self.update_status(f"Value: {values[-1]:.3f}", "black", "value")

            if self.measurement_active and self.daq.input_mode == "AI":
                try:
                    min_limit = float(self.min_limit_entry.get())
                    max_limit = float(self.max_limit_entry.get())
                    last_value = values[-1]
                    if last_value < min_limit or last_value > max_limit:
                        self.update_status("OUT OF LIMITS!", "red", "limits")
                    else:
                        self.update_status("Within limits", "green", "limits")
                except ValueError:
                    pass

            if self.measurement_active:
                elapsed = time.time() - self.measurement_start_time
                if elapsed > float(self.measurement_time_entry.get()):
                    self.stop_measurement()

            self.canvas.draw_idle()

        self.after(50, self.update_gui)


if __name__ == "__main__":
    app = DAQApp()
    app.mainloop()
