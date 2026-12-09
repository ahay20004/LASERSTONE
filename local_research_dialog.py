"""Native desktop intake uses local paths and avoids manuscript transfer over HTTP."""

import json
from dataclasses import replace
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from local_research_workbench import (
    PROJECT_IDS, list_memory, open_case, process_case, review_matlab, review_raman,
    review_raman_pair, review_scaps, save_raman_pair_result,
)
from projects.raman.compare import ORIGINS


def open_workbench(parent, *, project_id=None):
    if project_id is not None and project_id not in PROJECT_IDS:
        raise ValueError('Unknown local project')
    window = tk.Toplevel(parent)
    window.title('Local research workbench | مساحة العمل البحثية المحلية')
    window.geometry('760x520')
    window.minsize(620, 440)
    case = None
    receipt = None
    compared_pair = None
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
        nonlocal receipt, compared_pair
        receipt = None
        compared_pair = None
        try:
            summary, receipt = operation()
            receipt = replace(receipt, project_id=None if project.get() == 'General' else project.get())
            if receipt.kind == 'RAMAN_PAIR':
                compared_pair = summary, receipt
            current.set(f'{receipt.kind} · {receipt.status}')
            show(summary)
        except (OSError, ValueError, ArithmeticError, RuntimeError, ImportError, KeyError, TypeError):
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

    def raman_pair():
        pair = tk.Toplevel(window)
        pair.title('Compare Raman pair | مقارنة طيفين')
        pair.transient(window)
        frame = ttk.Frame(pair, padding=12)
        frame.pack(fill='both', expand=True)
        frame.columnconfigure(1, weight=1)
        ttk.Label(frame, text='Use the same calibrated grid | استخدم شبكة إزاحة معايرة مشتركة').grid(
            row=0, column=0, columnspan=3, sticky='w')
        paths = [tk.StringVar(pair), tk.StringVar(pair)]
        kinds = [tk.StringVar(pair), tk.StringVar(pair)]

        def choose(path):
            chosen = filedialog.askopenfilename(parent=pair, filetypes=[('Raman shift and intensity', '*.txt')])
            if chosen:
                path.set(chosen)

        for row, (label, path, kind) in enumerate(zip(
                ('Reference | المرجع', 'Subject | الطيف المقارن'), paths, kinds), start=1):
            ttk.Button(frame, text=label, command=lambda p=path: choose(p)).grid(row=row, column=0, sticky='ew')
            ttk.Entry(frame, textvariable=path, state='readonly', width=35).grid(row=row, column=1, sticky='ew')
            ttk.Combobox(frame, textvariable=kind, values=ORIGINS, state='readonly', width=29).grid(
                row=row, column=2, sticky='ew')
        tolerance = tk.StringVar(pair)
        minimum = tk.StringVar(pair)
        for row, (label, value) in enumerate((
                ('Peak tolerance (cm⁻¹) | سماحية القمم', tolerance),
                ('Minimum peak height | أقل ارتفاع للقمة', minimum)), start=3):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky='w')
            ttk.Entry(frame, textvariable=value).grid(row=row, column=1, sticky='ew')

        def compare():
            perform(lambda: review_raman_pair(
                paths[0].get(), paths[1].get(), reference_kind=kinds[0].get(), subject_kind=kinds[1].get(),
                tolerance=tolerance.get(), minimum_height=minimum.get()))
            if receipt is not None:
                pair.destroy()
            else:
                messagebox.showinfo('Raman', 'Check the files and parameters | تحقق من الملفات والمعاملات', parent=pair)

        ttk.Button(frame, text='Run comparison | شغّل المقارنة', command=compare).grid(
            row=5, column=0, columnspan=3, sticky='w', pady=8)
        pair.grab_set()

    def export_pair():
        if compared_pair is None:
            messagebox.showinfo('Raman', 'Compare two spectra first | قارن طيفين أولًا', parent=window)
            return
        destination = filedialog.asksaveasfilename(
            parent=window, defaultextension='.json', filetypes=[('Comparison JSON', '*.json')])
        if destination:
            try:
                result, pair_receipt = compared_pair
                save_raman_pair_result(result, pair_receipt, destination)
                current.set('Comparison exported | حُفظت نتيجة المقارنة')
            except (OSError, ValueError):
                current.set('Comparison export failed | تعذّر حفظ نتيجة المقارنة')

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
        ('Compare Raman pair | مقارنة طيفين', raman_pair),
        ('Export Raman comparison | تصدير نتيجة المقارنة', export_pair),
    )):
        ttk.Button(navigation, text=label, command=action).grid(
            row=index // 2, column=index % 2, sticky='ew', padx=5, pady=4)
    results.pack(fill='both', expand=True, padx=12, pady=10)
    return window
