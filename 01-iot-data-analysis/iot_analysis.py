"""IoT Energy & Environmental Data Analysis (Module 1).

Reads the UCI Appliances Energy Prediction time-series dataset and generates
five exploratory visualizations covering hourly consumption, outdoor temperature
distribution, indoor temperature-humidity correlation, wind speed distribution,
and inter-room temperature correlation.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    data_path = base_dir / "data" / "energydata_complete.csv"
    output_dir = base_dir / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(data_path, parse_dates=["date"])
    df.set_index("date", inplace=True)

    # 1. Average hourly appliance energy consumption
    plt.figure(figsize=(12, 6))
    df["Appliances"].resample("h").mean().plot(
        title="Average Hourly Appliance Energy Consumption"
    )
    plt.xlabel("Time (2016)")
    plt.ylabel("Energy Consumption (Wh)")
    plt.tight_layout()
    plt.savefig(output_dir / "iot_hourly_energy.png")
    plt.close()

    # 2. Outdoor temperature histogram
    plt.figure(figsize=(10, 6))
    df["T_out"].hist(bins=30)
    plt.title("Outdoor Temperature Distribution")
    plt.xlabel("Temperature (°C)")
    plt.ylabel("Frequency")
    plt.tight_layout()
    plt.savefig(output_dir / "iot_outdoor_temp_hist.png")
    plt.close()

    # 3. Temperature vs. humidity in Room 1
    plt.figure(figsize=(10, 6))
    sns.scatterplot(x="T1", y="RH_1", data=df)
    plt.title("Temperature vs. Humidity in Room 1")
    plt.xlabel("Temperature (°C)")
    plt.ylabel("Relative Humidity (%)")
    plt.tight_layout()
    plt.savefig(output_dir / "iot_temp_vs_humidity.png")
    plt.close()

    # 4. Wind speed boxplot
    plt.figure(figsize=(10, 6))
    sns.boxplot(x=df["Windspeed"])
    plt.title("Wind Speed Distribution")
    plt.xlabel("Wind Speed (m/s)")
    plt.ylabel("Observations", fontsize=12)
    plt.tight_layout()
    plt.savefig(output_dir / "iot_windspeed_boxplot.png")
    plt.close()

    # 5. Inter-room temperature correlation heatmap
    temp_columns = ["T1", "T2", "T3", "T4", "T5"]
    correlation_matrix = df[temp_columns].corr()
    plt.figure(figsize=(8, 6))
    sns.heatmap(correlation_matrix, annot=True, cmap="coolwarm")
    plt.title("Temperature Correlations Across Rooms")
    plt.tight_layout()
    plt.savefig(output_dir / "iot_room_temp_corr.png")
    plt.close()

    print(f"All 5 plots saved to: {output_dir}")


if __name__ == "__main__":
    main()
