"""Desktop entry point for the isolated spectral evidence workflow."""
import json
import tkinter as tk
from tkinter import filedialog, messagebox
from g23_spectral_evidence_hub import analyze_record

def open_evidence_dialog(parent):
    path = filedialog.askopenfilename(parent=parent, title="Open spectral evidence JSON", filetypes=[("JSON", "*.json")])
    if not path:
        return
    try:
        with open(path, encoding="utf-8") as stream:
            raw = json.load(stream)
        report = json.dumps(analyze_record(raw), ensure_ascii=False, indent=2, allow_nan=False)
    except (OSError, ValueError, TypeError, OverflowError) as exc:
        messagebox.showerror("Spectral evidence", str(exc), parent=parent)
        return
    window = tk.Toplevel(parent)
    window.title("LASERSTONE - Spectral Evidence")
    window.geometry("800x600")
    frame = tk.Frame(window)
    frame.pack(fill="both", expand=True)
    scroll = tk.Scrollbar(frame)
    scroll.pack(side="right", fill="y")
    output = tk.Text(frame, wrap="word", yscrollcommand=scroll.set)
    output.pack(fill="both", expand=True)
    scroll.config(command=output.yview)
    output.insert("1.0", report)
    output.config(state="disabled")
