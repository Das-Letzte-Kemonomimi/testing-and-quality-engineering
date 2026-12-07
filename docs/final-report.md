# Testing & Quality Engineering — Technical Report

**Author:** Das Letzte Kemonomimi (`Mimi`)

---

## 1. Module 1 — IoT Energy & Environmental Data Analysis

### 1.1 Overview
Exploratory data quality and time-series analysis performed on the UCI Appliances Energy Prediction dataset (`01-iot-data-analysis/data/energydata_complete.csv`) using Python, `pandas`, `matplotlib`, and `seaborn`.

The dataset spans **19,735 observations** across **29 columns** recorded between `2016-01-11 17:00:00` and `2016-05-27 18:00:00`.

### 1.2 Methodology
```python
df = pd.read_csv(data_path, parse_dates=["date"])
df.set_index("date", inplace=True)
```
Timestamps are parsed as `datetime` objects and set as the DataFrame index to enable time-based resampling (`resample("h").mean()`) alongside distributional and correlation analyses.

### 1.3 Visualizations & Key Results

#### Hourly Appliance Energy Consumption
![Hourly Appliance Energy Consumption](assets/iot_hourly_energy.png)

- **Observed range:** `10.0 Wh` to `1080.0 Wh` (mean `97.69 Wh`, median `60.0 Wh`).
- Hourly resampling clearly reveals diurnal consumption cycles and sharp peak load spikes above `500–600 Wh` against a ~`40–60 Wh` standby baseline.

#### Outdoor Temperature Distribution
![Outdoor Temperature Distribution](assets/iot_outdoor_temp_hist.png)

- **Observed range:** `-5.00 °C` to `26.10 °C` (mean `7.41 °C`).
- The 30-bin histogram exhibits a mild right-skewed distribution concentrated between `2 °C` and `11 °C`, consistent with late-winter through late-spring outdoor conditions.

#### Room 1 Temperature vs. Relative Humidity
![Temperature vs Humidity in Room 1](assets/iot_temp_vs_humidity.png)

- **Observed ranges:** `T1` between `16.79 °C` and `26.26 °C`; `RH_1` between `27.02%` and `63.36%`.
- Scatter clustering captures typical indoor comfort envelopes (`19–24 °C`, `35–48%` RH) and distinct temporal trajectory bands.

#### Wind Speed Distribution
![Wind Speed Distribution](assets/iot_windspeed_boxplot.png)

- **Observed range:** `0.00 m/s` to `14.00 m/s` (mean `4.04 m/s`, median `3.67 m/s`).
- The boxplot identifies high-wind outliers above ~`10.7 m/s` up to `14.00 m/s`.

#### Inter-Room Temperature Correlation
![Inter-Room Temperature Correlation](assets/iot_room_temp_corr.png)

- Pearson correlations across rooms `T1`–`T5` range from `0.72` (`T2`–`T5`) to `0.89` (`T1`–`T3`, `T1`–`T5`, `T3`–`T5`), indicating strong thermal coupling across the monitored indoor zones.

---

## 2. Module 2 — Interactive Linear Regression GUI

### 2.1 Implemented Capabilities
Built with `tkinter`, `ttk`, `pandas`, `numpy`, `matplotlib`, and `scikit-learn` (`02-linear-regression-gui/regression_app.py`):

1. **Semicolon-delimited CSV import** (`pd.read_csv(file_path, delimiter=";")`) with column-count validation (`>= 2` columns).
2. **Scrollable tabular viewer** (`ttk.Treeview` with vertical and horizontal `ttk.Scrollbar` widgets).
3. **Embedded Matplotlib canvas** (`FigureCanvasTkAgg`) for scatter plots and fitted line overlays.
4. **Linear / Logarithmic Y-axis toggle** (`Log Y?` checkbox) with positive-value validation (`any(y <= 0)` guard).
5. **Least-squares regression** using `sklearn.linear_model.LinearRegression` to fit $y = a + bx$, populating dedicated `a` (intercept) and `b` (slope) fields formatted to two decimal places and rendering a 100-point interpolated regression line.

### 2.2 Verification Results
Tested on `02-linear-regression-gui/sample_data/linear_a_1_b_8.csv` (100 points over `X = 0.0` to `50.0`):
- **Fitted intercept (`a`):** `7.67` (`7.6713`)
- **Fitted slope (`b`):** `0.97` (`0.9697`)

| Linear Y Scale | Logarithmic Y Scale |
| :---: | :---: |
| ![Linear Regression - Linear Scale](assets/regression_linear.png) | ![Linear Regression - Log Scale](assets/regression_log.png) |

---

## 3. Module 3 — NI myDAQ Acquisition & Signal Generation

### 3.1 Task 1: Basic AI / DI Sampling (`task1_basic_ai_di.py`)
Performs 50 sequential single-point reads on `myDAQ2/ai0` (analog voltage) and `myDAQ2/port0/line0` (digital logic state) at `0.5 s` intervals.

![Task 1 Console Output](assets/daq_task1_console.png)

Hardware test output verified live analog readings (`~4.09 V`, stepping down to `2.49 V` and `1.64 V` via potentiometer adjustment) alongside digital switch state transitions (`False -> True -> False`).

### 3.2 Task 2: Continuous Multi-Threaded Acquisition (`task2_continuous_daq.py`)
Encapsulates NI-DAQmx continuous sampling inside the `DAQAcquisition` class:
- Runs `_acquisition_loop()` in a background thread (`1000 Hz`, `[-10.0, 10.0] V`, `100 ms` read timeout).
- Protects the shared sample buffer with `threading.Lock()` and exposes thread-safe `get_samples()` draining.
- Handles `nidaqmx.DaqError` buffer timeouts (`-200284`) cleanly.

![Task 2 Continuous Acquisition Plot](assets/daq_task2_continuous.png)

Hardware test streamed **1,040–1,058 samples/second** continuously while plotting live analog voltage waveforms (`0.0 V` to `3.5 V`).

### 3.3 Task 3: DAQ Control System GUI (`task3_daq_control_gui.py`)
Full-featured Tkinter instrumentation interface (`DAQApp`) built around a `10,000`-sample `collections.deque` rolling buffer:
- **Selectable input mode:** `AI` (continuous voltage at configurable sample rate & min/max range) or `DI` (digital logic level).
- **Rolling time-window plot:** Refreshes every `50 ms` to render the trailing `window_size` seconds smoothly.
- **Pass/fail limit monitoring:** Evaluates live readings against `[Limit min, Limit max]` and updates status indicators (`Within limits` in green vs. `OUT OF LIMITS!` in red).
- **Automated CSV export & cyclic auto mode:** Saves timestamped `measurement_YYYYMMDD_HHMMSS.csv` files upon measurement completion and optionally restarts after a configurable delay.

| Active AI Monitoring (Potentiometer Sweep) | Active DI Monitoring (Logic Pulses) |
| :---: | :---: |
| ![AI Rolling Window](assets/daq_task3_ai_monitoring.png) | ![DI Rolling Window](assets/daq_task3_di_monitoring.png) |

**Captured Hardware Recordings (`03-daq-acquisition-and-generator/sample_recordings/`):**
- `measurement_ai_sample_1.csv`: **10,000 samples** (`1.31 s – 11.30 s`), measured voltage `-0.0018 V` to `4.3182 V`.
- `measurement_ai_sample_2.csv`: **10,000 samples** (`8.14 s – 18.13 s`), baseline noise floor `-0.0018 V` to `0.0011 V`.

### 3.4 Task 4: Analog Output Signal Generator (`task4_signal_generator.py`)
Implements `SignalGenerator` and `GeneratorApp` using `AnalogSingleChannelWriter` on `myDAQ2/ao0` at `10,000 Hz`:
- Supports **Sine** and **PWM** waveform generation in a dedicated daemon thread.
- Validates amplitude (`0–10 V`), frequency (`> 0 Hz`), and PWM duty cycle (`0–100%`) prior to starting output, dynamically enabling/disabling the duty-cycle input and Start/Stop controls.

| Sine Idle Configuration | Active PWM Generation (`1000 Hz`, `5 V`, `50%`) |
| :---: | :---: |
| ![AO Sine Idle](assets/daq_task4_sine_idle.png) | ![AO PWM Active](assets/daq_task4_pwm_active.png) |

---

## 4. Technical Stack

| Library / Tool | Purpose |
| :--- | :--- |
| `pandas` | CSV ingestion, time-series indexing, hourly resampling |
| `numpy` | Vectorized array operations and waveform synthesis |
| `matplotlib` / `seaborn` | Static EDA visualizations and embedded live Tkinter plots |
| `scikit-learn` | Ordinary least-squares linear regression (`LinearRegression`) |
| `tkinter` / `ttk` | Native desktop instrumentation GUIs |
| `nidaqmx` | NI myDAQ hardware control (AI, DI, AO) |
| `threading` / `collections.deque` | Thread-safe continuous I/O and bounded rolling buffers |
