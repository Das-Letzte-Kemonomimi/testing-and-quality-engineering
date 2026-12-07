"""Interactive Linear Regression GUI Application (Module 2).

Tkinter desktop tool for loading semicolon-delimited CSV datasets, inspecting
tabular (X, Y) pairs in a scrollable Treeview, plotting data on linear or
logarithmic Y scales, and fitting an ordinary least-squares line y = a + b*x.
"""

from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression


class LinearRegressionApp:
    """Main Tkinter GUI controller for CSV inspection and linear regression."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Linear Regression Analysis")
        self.root.geometry("1000x600")

        self.data: pd.DataFrame | None = None
        self.log_scale = tk.BooleanVar(value=False)
        self.default_data_dir = Path(__file__).resolve().parent / "sample_data"

        # Top control bar
        self.button_frame = ttk.Frame(root)
        self.button_frame.pack(fill=tk.X, padx=10, pady=5)

        self.load_button = ttk.Button(
            self.button_frame, text="Load Data", width=15, command=self.load_data
        )
        self.load_button.grid(row=0, column=0, padx=5, pady=5)

        self.plot_button = ttk.Button(
            self.button_frame, text="Plot", width=15, command=self.plot_data
        )
        self.plot_button.grid(row=0, column=1, padx=5, pady=5)

        self.regression_button = ttk.Button(
            self.button_frame,
            text="Calculate Regression",
            width=18,
            command=self.calculate_regression,
        )
        self.regression_button.grid(row=0, column=2, padx=5, pady=5)

        self.log_checkbox = ttk.Checkbutton(
            self.button_frame, text="Log Y?", variable=self.log_scale
        )
        self.log_checkbox.grid(row=0, column=3, padx=20, pady=5, sticky=tk.W)

        ttk.Label(self.button_frame, text="a").grid(row=0, column=4, padx=5)
        self.a_entry = ttk.Entry(self.button_frame, width=8)
        self.a_entry.grid(row=0, column=5, padx=5)
        self.a_entry.insert(0, "0")

        ttk.Label(self.button_frame, text="b").grid(row=0, column=6, padx=5)
        self.b_entry = ttk.Entry(self.button_frame, width=8)
        self.b_entry.grid(row=0, column=7, padx=5)
        self.b_entry.insert(0, "0")

        # Main workspace split into chart (left) and data table (right)
        self.content_frame = ttk.Frame(root)
        self.content_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        self.plot_frame = ttk.Frame(self.content_frame)
        self.plot_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.data_frame = ttk.LabelFrame(self.content_frame, text="Data")
        self.data_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10)

        self.figure = plt.Figure(figsize=(6, 5), dpi=100)
        self.ax = self.figure.add_subplot(111)
        self.ax.set_xlabel("Time")
        self.ax.set_ylabel("Amplitude")
        self.ax.set_xlim(0, 100)
        self.ax.set_ylim(-10, 10)
        self.ax.grid(True)

        self.canvas = FigureCanvasTkAgg(self.figure, self.plot_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        columns = ("X", "Y")
        self.tree = ttk.Treeview(self.data_frame, columns=columns, show="headings")
        self.tree.heading("X", text="X")
        self.tree.heading("Y", text="Y")

        vsb = ttk.Scrollbar(self.data_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(
            self.data_frame, orient="horizontal", command=self.tree.xview
        )
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(column=0, row=0, sticky="nsew")
        vsb.grid(column=1, row=0, sticky="ns")
        hsb.grid(column=0, row=1, sticky="ew")

        self.data_frame.grid_columnconfigure(0, weight=1)
        self.data_frame.grid_rowconfigure(0, weight=1)

    def load_data(self) -> None:
        """Load semicolon-delimited CSV data and populate the table view."""
        try:
            file_path = filedialog.askopenfilename(
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
                initialdir=str(self.default_data_dir),
            )
            if not file_path:
                return

            self.data = pd.read_csv(file_path, delimiter=";")
            if len(self.data.columns) < 2:
                messagebox.showerror("Error", "CSV file must have at least 2 columns")
                return

            for item in self.tree.get_children():
                self.tree.delete(item)

            for _, row in self.data.iterrows():
                self.tree.insert("", "end", values=(row.iloc[0], row.iloc[1]))

            for col in ("X", "Y"):
                self.tree.column(col, width=100)
        except Exception as exc:
            messagebox.showerror("Error", f"Failed to load data: {exc}")

    def plot_data(self) -> None:
        """Render scatter plot of loaded (X, Y) points with optional log Y scale."""
        if self.data is None or len(self.data) == 0:
            messagebox.showerror("Error", "No data to plot")
            return

        try:
            self.ax.clear()
            x = self.data.iloc[:, 0].values
            y = self.data.iloc[:, 1].values

            if self.log_scale.get():
                if any(y <= 0):
                    messagebox.showerror(
                        "Error", "Cannot use logarithmic scale with non-positive values"
                    )
                    return
                self.ax.set_yscale("log")
            else:
                self.ax.set_yscale("linear")

            self.ax.scatter(x, y, color="blue", s=30)
            self.ax.set_xlabel("Time")
            self.ax.set_ylabel("Amplitude")
            self.ax.grid(True)
            self.canvas.draw()
        except Exception as exc:
            messagebox.showerror("Error", f"Failed to plot data: {exc}")

    def calculate_regression(self) -> None:
        """Fit linear model y = a + b*x, update fields, and overlay regression line."""
        if self.data is None or len(self.data) == 0:
            messagebox.showerror("Error", "No data to calculate regression")
            return

        try:
            x = self.data.iloc[:, 0].values.reshape(-1, 1)
            y = self.data.iloc[:, 1].values

            model = LinearRegression()
            model.fit(x, y)

            a = float(model.intercept_)
            b = float(model.coef_[0])

            self.a_entry.delete(0, tk.END)
            self.a_entry.insert(0, f"{a:.2f}")

            self.b_entry.delete(0, tk.END)
            self.b_entry.insert(0, f"{b:.2f}")

            self.plot_data()

            x_range = np.linspace(float(x.min()), float(x.max()), 100)
            y_range = a + b * x_range
            self.ax.plot(x_range, y_range, color="red", linewidth=2)
            self.canvas.draw()
        except Exception as exc:
            messagebox.showerror("Error", f"Failed to calculate regression: {exc}")


if __name__ == "__main__":
    root = tk.Tk()
    app = LinearRegressionApp(root)
    root.mainloop()
