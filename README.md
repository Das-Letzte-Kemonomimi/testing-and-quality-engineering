# Testing & Quality Engineering Suite

A progressive Python engineering suite covering **IoT time-series quality analysis**, **interactive linear regression modeling**, and **real-time NI myDAQ hardware data acquisition, limit monitoring, and analog signal generation**.

**Author:** Das Letzte Kemonomimi (`Mimi`)

---

## Repository Structure

```text
testing-and-quality-engineering/
├── README.md
├── requirements.txt
├── docs/
│   ├── final-report.md                              # Full English technical report
│   └── assets/                                      # Verified plots & hardware screenshots
├── 01-iot-data-analysis/
│   ├── iot_analysis.py                              # Exploratory IoT energy & climate plots
│   ├── data/
│   │   └── energydata_complete.csv                  # 19,735-row UCI IoT sensor dataset
│   └── output/
├── 02-linear-regression-gui/
│   ├── regression_app.py                            # Tkinter + scikit-learn OLS fitting GUI
│   └── sample_data/                                 # Linear & exponential CSV test datasets
└── 03-daq-acquisition-and-generator/
    ├── task1_basic_ai_di.py                         # Sequential NI myDAQ AI/DI polling
    ├── task2_continuous_daq.py                      # Threaded continuous AI buffer engine
    ├── task3_daq_control_gui.py                     # Real-time rolling-window GUI + limit checks
    ├── task4_signal_generator.py                    # Threaded AO Sine / PWM signal generator GUI
    └── sample_recordings/                           # Captured 10,000-sample hardware CSV logs
```

---

## What Was Done & Achieved

### Module 1 — IoT Energy & Environmental Data Analysis
**Location:** [`01-iot-data-analysis/`](01-iot-data-analysis/iot_analysis.py)

- **What was built:** Automated exploratory data analysis pipeline ingesting 29 sensor channels from `energydata_complete.csv` (`2016-01-11 17:00:00` to `2016-05-27 18:00:00`, **19,735 observations**) into a datetime-indexed `pandas` DataFrame and generating five diagnostic plots via `matplotlib` and `seaborn`.
- **Verified results:**
  - **Appliance energy (`Appliances`):** Ranged from `10.0 Wh` to `1080.0 Wh` (mean **`97.69 Wh`**, median **`60.0 Wh`**); hourly resampling exposes diurnal usage cycles and peak load spikes above `500–600 Wh`.
  - **Outdoor temperature (`T_out`):** Spanned **`-5.00 °C` to `26.10 °C`** (mean **`7.41 °C`**) with a right-skewed distribution peaking around `5–7 °C`.
  - **Indoor climate (`T1` vs. `RH_1`):** Room 1 temperature ranged from `16.79 °C` to `26.26 °C` and relative humidity from `27.02%` to `63.36%`.
  - **Wind speed (`Windspeed`):** Mean **`4.04 m/s`**, median **`3.67 m/s`**, with high-wind outliers up to **`14.00 m/s`**.
  - **Inter-room temperature correlation (`T1`–`T5`):** Strong positive thermal coupling across all five indoor sensors (**`r = 0.72` to `0.89`**).

| Hourly Energy Consumption | Outdoor Temperature Histogram | Room Temperature Correlations |
| :---: | :---: | :---: |
| ![Hourly Energy](docs/assets/iot_hourly_energy.png) | ![Outdoor Temp](docs/assets/iot_outdoor_temp_hist.png) | ![Temp Correlation](docs/assets/iot_room_temp_corr.png) |

---

### Module 2 — Interactive Linear Regression GUI
**Location:** [`02-linear-regression-gui/`](02-linear-regression-gui/regression_app.py)

- **What was built:** Desktop quality-inspection GUI built with `tkinter`/`ttk`, `pandas`, `matplotlib` (`FigureCanvasTkAgg`), and `scikit-learn` (`LinearRegression`). Supports loading European semicolon-delimited CSV files, inspecting `(X, Y)` records in a dual-scrollbar `Treeview` table, toggling linear vs. logarithmic Y-axis scales (with non-positive value guards), and computing ordinary least-squares fits ($y = a + bx$) with interpolated line overlays.
- **Verified results:**
  - Validated against six synthetic linear and exponential benchmark CSVs in [`sample_data/`](02-linear-regression-gui/sample_data/).
  - On `linear_a_1_b_8.csv` (`100` samples over `X = 0.0–50.0`), the application computed **`a = 7.67`** (`7.6713`) and **`b = 0.97`** (`0.9697`) and rendered both linear and log-scale regression overlays cleanly.

| Linear Y Scale (`a = 7.67, b = 0.97`) | Logarithmic Y Scale |
| :---: | :---: |
| ![Linear Scale](docs/assets/regression_linear.png) | ![Log Scale](docs/assets/regression_log.png) |

---

### Module 3 — NI myDAQ Acquisition, Pass/Fail Monitoring & Signal Generation
**Location:** [`03-daq-acquisition-and-generator/`](03-daq-acquisition-and-generator/)

Implemented a four-stage hardware test & measurement stack using `nidaqmx`, `threading`, `collections.deque`, `numpy`, and `tkinter`, verified against physical NI myDAQ hardware (potentiometer, proximity/switch input, and analog output):

1. **Basic AI/DI Polling ([`task1_basic_ai_di.py`](03-daq-acquisition-and-generator/task1_basic_ai_di.py)):**
   - Sequentially samples `myDAQ2/ai0` and `myDAQ2/port0/line0` (50 iterations at `0.5 s` intervals).
   - Hardware run confirmed live analog voltage tracking (`4.09 V` stepping down to `2.49 V` and `1.64 V`) alongside digital switch transitions (`False → True → False`).
2. **Continuous Multi-Threaded Acquisition ([`task2_continuous_daq.py`](03-daq-acquisition-and-generator/task2_continuous_daq.py)):**
   - Encapsulates `nidaqmx.Task` in a thread-safe `DAQAcquisition` class (`1000 Hz`, `±10.0 V`, `threading.Lock` buffer protection, `READ_ALL_AVAILABLE` with `100 ms` timeout).
   - Hardware run sustained **`1,040–1,058 samples/second`** with live waveform plotting (`0.0–3.5 V`).
3. **Real-Time DAQ Control GUI ([`task3_daq_control_gui.py`](03-daq-acquisition-and-generator/task3_daq_control_gui.py)):**
   - Integrates selectable `AI`/`DI` modes, a `10,000`-sample bounded `deque` rolling buffer, `50 ms` GUI refresh cycle, real-time **`Within limits` / `OUT OF LIMITS!`** pass/fail evaluation, cyclic auto-measurement scheduling, and automatic timestamped CSV export.
   - Captured two verified **10,000-sample** hardware datasets in [`sample_recordings/`](03-daq-acquisition-and-generator/sample_recordings/):
     - `measurement_ai_sample_1.csv`: `1.31 s – 11.30 s`, voltage sweep **`-0.0018 V` to `4.3182 V`**.
     - `measurement_ai_sample_2.csv`: `8.14 s – 18.13 s`, idle noise floor **`-0.0018 V` to `0.0011 V`**.
4. **Analog Output Signal Generator ([`task4_signal_generator.py`](03-daq-acquisition-and-generator/task4_signal_generator.py)):**
   - Generates continuous **Sine** and **PWM** signals on `myDAQ2/ao0` at `10,000 Hz` via `AnalogSingleChannelWriter` in a background thread, with GUI input validation (`0–10 V` amplitude, `> 0 Hz` frequency, `0–100%` PWM duty cycle).

| Task 1: AI/DI Console Readings | Task 2: Continuous Acquisition | Task 3: Rolling Window AI & Limits |
| :---: | :---: | :---: |
| ![Task 1 Console](docs/assets/daq_task1_console.png) | ![Task 2 Plot](docs/assets/daq_task2_continuous.png) | ![Task 3 AI GUI](docs/assets/daq_task3_ai_monitoring.png) |

| Task 3: Digital Input Pulses | Task 4: AO Signal Generator (Sine Idle) | Task 4: AO PWM Active (`1000 Hz, 5 V, 50%`) |
| :---: | :---: | :---: |
| ![Task 3 DI GUI](docs/assets/daq_task3_di_monitoring.png) | ![Task 4 Sine](docs/assets/daq_task4_sine_idle.png) | ![Task 4 PWM](docs/assets/daq_task4_pwm_active.png) |

> See [`docs/final-report.md`](docs/final-report.md) for the complete technical walkthrough and code-level documentation.

---

## Quick Start

### 1. Install Dependencies
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Run Software Modules (No Hardware Required)
```bash
# Module 1: Generate the 5 IoT exploratory plots into 01-iot-data-analysis/output/
python 01-iot-data-analysis/iot_analysis.py

# Module 2: Launch the Interactive Linear Regression GUI
python 02-linear-regression-gui/regression_app.py
```

### 3. Run Hardware Modules (Requires NI-DAQmx Driver & NI myDAQ / Simulated Device)
```bash
# Task 1: Sequential AI/DI console sampling
python 03-daq-acquisition-and-generator/task1_basic_ai_di.py

# Task 2: Threaded continuous AI acquisition & live plot
python 03-daq-acquisition-and-generator/task2_continuous_daq.py

# Task 3: Full DAQ Control System GUI with rolling window & pass/fail limits
python 03-daq-acquisition-and-generator/task3_daq_control_gui.py

# Task 4: Analog Output Sine/PWM Signal Generator GUI
python 03-daq-acquisition-and-generator/task4_signal_generator.py
```
*(Adjust channel names such as `myDAQ2/ai0` or `myDAQ3/ai0` in the scripts to match your NI MAX device identifier.)*
