"""Read-only review of saved SCAPS curves through the existing G23 exchange."""

from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from g23_simulation_exchange_contract import format_scaps_iv_summary, inspect_scaps_iv

ROOT = Path(__file__).resolve().parents[1]


def review_saved_scaps(parent):
    source = filedialog.askopenfilename(
        parent=parent,
        title="Select a saved SCAPS I–V export | اختر منحنى SCAPS محفوظًا",
        initialdir=ROOT / "reports",
        filetypes=[("SCAPS I–V export", "*.iv")],
    )
    if not source:
        return
    try:
        summary = format_scaps_iv_summary(inspect_scaps_iv(source))
    except (OSError, ValueError) as error:
        messagebox.showerror("SCAPS I–V review | مراجعة SCAPS", str(error), parent=parent)
        return

    window = tk.Toplevel(parent)
    window.title("Saved SCAPS I–V review | مراجعة منحنى SCAPS محفوظ")
    window.geometry("850x560")
    contents = tk.Text(window, wrap="word")
    scroll = ttk.Scrollbar(window, orient="vertical", command=contents.yview)
    contents.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    contents.pack(side="left", fill="both", expand=True)
    contents.insert("1.0", summary)
    contents.configure(state="disabled")
