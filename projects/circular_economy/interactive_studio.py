import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

from projects.circular_economy.cei_intelligence import (
    information_value, scenario_optimization
)
from projects.circular_economy.research_intelligence import (
    survey_summary, compare_measurements
)

class Studio:
    def __init__(self, root):
        self.root = root
        self.root.title("LASERSTONE - Circular Economy Studio")
        self.root.geometry("850x760")
        self.entries = {}
        self.field_data = None
        self.result = None

        fields = [
            ("prior", "High-quality probability", 0.4),
            ("cse", "Conventional sensitivity", 0.7),
            ("csp", "Conventional specificity", 0.7),
            ("cc", "Conventional cost", 10),
            ("lse", "Laser sensitivity", 0.9),
            ("lsp", "Laser specificity", 0.9),
            ("lc", "Laser cost", 35),
            ("ah", "Action A - high quality", 500),
            ("al", "Action A - low quality", -100),
            ("bh", "Action B - high quality", 200),
            ("bl", "Action B - low quality", 100)
        ]

        ttk.Label(
            root,
            text="LASERSTONE | LS-CEI",
            font=("Arial", 20, "bold")
        ).pack(pady=12)

        ttk.Label(
            root,
            text="Economic inputs: SAR/tonne | Unvalidated assumptions"
        ).pack()

        frame = ttk.Frame(root, padding=10)
        frame.pack(fill="x")

        for i, (key, label, value) in enumerate(fields):
            ttk.Label(frame, text=label).grid(
                row=i, column=0, sticky="w", pady=2
            )
            entry = ttk.Entry(frame, width=20)
            entry.insert(0, str(value))
            entry.grid(row=i, column=1, padx=10)
            self.entries[key] = entry

        buttons = ttk.Frame(root)
        buttons.pack(pady=10)

        ttk.Button(
            buttons, text="Calculate",
            command=self.calculate
        ).pack(side="left", padx=5)

        ttk.Button(
            buttons, text="Import CSV",
            command=self.load_csv
        ).pack(side="left", padx=5)

        ttk.Button(
            buttons, text="Export JSON",
            command=self.export
        ).pack(side="left", padx=5)

        self.output = tk.Text(
            root, height=18, wrap="word",
            background="#102b47", foreground="white"
        )
        self.output.pack(fill="both", expand=True, padx=15, pady=10)
        self.calculate()

    def calculate(self):
        self.result = None
        try:
            v = {k: float(e.get()) for k, e in self.entries.items()}
            a = (v["ah"], v["al"])
            b = (v["bh"], v["bl"])

            conventional = information_value(
                v["prior"], v["cse"], v["csp"], a, b, v["cc"]
            )

            laser = information_value(
                v["prior"], v["lse"], v["lsp"], a, b, v["lc"]
            )

            self.result = {
                "conventional": conventional,
                "laser": laser,
                "incremental_net_value": laser["NMV"] - conventional["NMV"],
                "break_even_laser_cost": (
                    laser["EVSI"] - conventional["EVSI"] + v["cc"]
                ),
                "survey_summary": self.field_data,
                "unit": "SAR/tonne",
                "evidence": "UNVALIDATED_ASSUMPTIONS",
                "scientific_validation": False,
                "release_authorized": False
            }

            self.output.delete("1.0", tk.END)
            self.output.insert(
                tk.END, json.dumps(self.result, indent=2, allow_nan=False)
            )

        except Exception as exc:
            self.result = None
            messagebox.showerror("Calculation error", str(exc))

    def load_csv(self):
        path = filedialog.askopenfilename(
            filetypes=[("CSV files", "*.csv")]
        )
        if not path:
            return

        self.field_data = None
        self.result = None
        try:
            self.field_data = survey_summary(path)
            self.calculate()
        except Exception as exc:
            self.calculate()
            messagebox.showerror("CSV error", str(exc))

    def export(self):
        self.calculate()
        if self.result is None:
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")]
        )

        if path:
            Path(path).write_text(
                json.dumps(self.result, indent=2, allow_nan=False),
                encoding="utf-8"
            )
            messagebox.showinfo("Export", "Export complete")

def self_test():
    result = compare_measurements(
        .4, (.7,.7,10), (.9,.9,35),
        (500,-100), (200,100)
    )
    assert abs(result["incremental_net_value"] - 23) < 1e-8
    print("CE ECONOMIC REFERENCE: PASS")

if __name__ == "__main__":
    self_test()
    root = tk.Tk()
    Studio(root)
    root.mainloop()
