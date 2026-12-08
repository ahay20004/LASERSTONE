"""Native desktop intake uses local paths and avoids manuscript transfer over HTTP."""

import json
from dataclasses import replace
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from local_research_workbench import PROJECT_IDS, list_memory, open_case, process_case, review_matlab, review_raman, review_scaps


def open_workbench(parent, *, project_id=None):
    if project_id is not None and project_id not in PROJECT_IDS:
        raise ValueError('Unknown local project')
    window = tk.Toplevel(parent)
    window.title('Local research workbench | مساحة العمل البحثية المحلية')
    window.geometry('760x520')
    window.minsize(620, 440)
    case = None
    receipt = None
    results = tk.Text(window, height=16, wrap='word', state='disabled')
    current = tk.StringVar(value='Select a DOCX or saved simulation | اختر مخطوطة أو ملف محاكاة محفوظًا')
    project = tk.StringVar(value=project_id or 'General')
    origin = tk.StringVar(value='SYNTHETIC')

    def show(payload):
        results.configure(state='normal')
        results.delete('1.0', 'end')
        results.insert('1.0', json.dumps(payload, ensure_ascii=False, indent=2))
        results.configure(state='disabled')

    def perform(operation):
        nonlocal receipt
        receipt = None
        try:
            summary, receipt = operation()
            receipt = replace(receipt, project_id=None if project.get() == 'General' else project.get())
            current.set(f'{receipt.kind} · {receipt.status}')
            show(summary)
        except (OSError, ValueError, RuntimeError, ImportError, KeyError, TypeError):
            current.set('Review required | يلزم التحقق من الملف أو المدخلات')
            show({'status': 'REVIEW_REQUIRED'})

    def select_file(label, pattern):
        return filedialog.askopenfilename(parent=window, filetypes=[(label, pattern)])

    def ingest():
        nonlocal case
        selected = select_file('Word document', '*.docx')
        if selected:
            case = None

            def audit():
                nonlocal case
                candidate = open_case(selected)
                outcome = process_case(candidate)
                case = candidate
                return outcome

            perform(audit)

    def export():
        if case is None:
            messagebox.showinfo('Research', 'Select and audit a DOCX first | اختر مخطوطة وافحصها أولًا', parent=window)
            return
        changes = select_file('Approved edits', '*.json')
        if not changes:
            return
        output = filedialog.asksaveasfilename(parent=window, defaultextension='.zip', filetypes=[('ZIP draft', '*.zip')])
        if not output:
            return

        def draft():
            with Path(changes).open('rb') as stream:
                data = stream.read(1024 * 1024 + 1)
            if len(data) > 1024 * 1024:
                raise ValueError('Edit list exceeds the local input size')
            return process_case(case, destination=output, edits=json.loads(data))

        perform(draft)

    def scaps():
        selected = select_file('SCAPS I–V export', '*.iv')
        if selected:
            perform(lambda: review_scaps(selected))

    def matlab():
        request = select_file('MATLAB request JSON', '*.json')
        if request:
            result = select_file('MATLAB result JSON', '*.json')
            if result:
                perform(lambda: review_matlab(request, result))

    def raman():
        selected = select_file('Raman shift and intensity', '*.txt')
        if selected:
            perform(lambda: review_raman(selected, origin.get()))

    def archive():
        if receipt is None:
            messagebox.showinfo('Evidence', 'Run an audit first | نفّذ فحصًا أولًا', parent=window)
            return
        try:
            reference = receipt.record()
            window.clipboard_clear()
            window.clipboard_append(reference)
            show({'reference': reference, 'use': 'Paste this local evidence reference into a Council review'})
        except (OSError, ValueError):
            show({'status': 'EVIDENCE_SAVE_FAILED'})

    def memory():
        selected = project.get()
        receipts = [row for row in list_memory() if selected == 'General' or row['project_id'] == selected]
        show({'receipts': receipts})

    ttk.Label(window, textvariable=current).pack(fill='x', padx=12, pady=8)
    selectors = ttk.Frame(window)
    selectors.pack(fill='x', padx=12)
    ttk.Label(selectors, text='Project | المشروع').grid(row=0, column=0, sticky='w')
    ttk.Combobox(selectors, state='readonly', textvariable=project, values=('General', *PROJECT_IDS)).grid(row=0, column=1, padx=5)
    ttk.Label(selectors, text='Raman input | مصدر طيف رامان').grid(row=1, column=0, sticky='w')
    ttk.Combobox(selectors, state='readonly', textvariable=origin, width=32,
                 values=('SYNTHETIC', 'PUBLISHED_EXPERIMENTAL_REFERENCE', 'PROJECT_MEASUREMENT')).grid(row=1, column=1, padx=5)
    navigation = ttk.Frame(window, padding=8)
    navigation.pack(fill='x')
    for index, (label, action) in enumerate((
        ('Audit manuscript | فحص المخطوطة', ingest), ('Export draft | إخراج مسودة', export),
        ('Review SCAPS | مراجعة SCAPS', scaps), ('Review MATLAB | مراجعة MATLAB', matlab),
        ('Compare Raman reference | مقارنة مرجع رامان', raman),
        ('Save and copy evidence | حفظ الدليل ونسخ مرجعه', archive),
        ('Scientific memory | الذاكرة العلمية', memory),
    )):
        ttk.Button(navigation, text=label, command=action).grid(
            row=index // 2, column=index % 2, sticky='ew', padx=5, pady=4)
    results.pack(fill='both', expand=True, padx=12, pady=10)
    return window
