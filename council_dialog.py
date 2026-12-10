"""Local human-operated council workspace; no network or execution."""
import json
from queue import Empty, Queue
from threading import Thread
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from council_workspace import CouncilWorkspace, QUESTIONS
from agent_council import ROLES
from city.research_labs import review_saved_scaps
from local_research_dialog import open_workbench

def open_council():
    from local_optical_controls import PLATFORM_VERSION
    from local_unified_view import checkout_identity
    workspace = CouncilWorkspace()
    root = tk.Tk()
    studio_server = None
    root.title("LASERSTONE | مجلس الوكلاء")
    root.geometry("850x720")
    root.minsize(640, 520)
    header = tk.Frame(root, bg="#102b47", padx=20, pady=18)
    header.pack(fill="x")
    tk.Label(header, text="LASERSTONE™", font=("Segoe UI",22,"bold"), bg="#102b47", fg="#9de5ee").pack(anchor="w")
    tk.Label(header, text="Scientific Advisory Council | مجلس المراجعة العلمية", bg="#102b47", fg="white").pack(anchor="w")
    revision, state = checkout_identity()
    tk.Label(header, text=f"{PLATFORM_VERSION} · {revision} · {state}", bg="#102b47", fg="white").pack(anchor="w")

    def browser_server():
        from research_studio_v8.app import create_server

        nonlocal studio_server
        if studio_server is None:
            studio_server = create_server(platform=True)
            Thread(target=studio_server.serve_forever, daemon=True).start()
        return studio_server

    def open_scientific_view():
        try:
            from research_studio_v8.app import open_platform

            if not open_platform(browser_server()):
                raise OSError("Browser could not be opened")
        except (OSError, ValueError, ImportError) as exc:
            messagebox.showerror("LASERSTONE", str(exc), parent=root)
    def open_economy_studio():
        from projects.circular_economy.interactive_studio import Studio

        Studio(tk.Toplevel(root))

    def open_research_studio():
        try:
            from research_studio_v8.app import open_workspace

            if not open_workspace(browser_server()):
                raise OSError("Browser could not be opened")
        except (OSError, ValueError, ImportError) as exc:
            messagebox.showerror("Research Studio | الاستوديو البحثي", str(exc), parent=root)

    def close_workspace():
        if studio_server is not None:
            studio_server.shutdown()
            studio_server.server_close()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", close_workspace)
    navigation = ttk.Frame(root)
    navigation.pack(fill="x", padx=16, pady=6)
    for index, (text, action) in enumerate((
        ("Scientific platform | المنصة العلمية", open_scientific_view),
        ("Economy studio | استوديو الاقتصاد", open_economy_studio),
        ("Review SCAPS I–V | مراجعة SCAPS", lambda: review_saved_scaps(root)),
        ("Research Studio V8 | الاستوديو البحثي", open_research_studio),
        ("Research workbench | مساحة العمل البحثية", lambda: open_workbench(root)),
    )):
        ttk.Button(navigation, text=text, command=action).grid(
            row=index // 2, column=index % 2, sticky="ew", padx=(0, 6), pady=2)
    tabs = ttk.Notebook(root)
    tabs.pack(fill="x", padx=16, pady=12)
    task, rev, dec = [ttk.Frame(tabs,padding=12) for _ in range(3)]
    for frame, name in zip((task,rev,dec),("Task | المهمة","Review | المراجعة","Decision | القرار")):
        tabs.add(frame,text=name)
    def field(frame,label):
        ttk.Label(frame,text=label).pack(anchor="w")
        v=tk.StringVar()
        ttk.Entry(frame,textvariable=v).pack(fill="x",pady=(0,6))
        return v
    ident=field(task,"Task ID | معرف المهمة")
    summary=field(task,"Summary | وصف المهمة")
    roles={role:tk.BooleanVar() for role in ROLES}
    for role,var in roles.items():
        ttk.Checkbutton(task,text=role,variable=var).pack(anchor="w")
    reviewer=field(rev,"Assigned reviewer | المراجع المكلف")
    position=tk.StringVar(value="revise")
    ttk.Combobox(rev,textvariable=position,values=("approve","revise","reject"),state="readonly").pack(fill="x")
    reason=field(rev,"Rationale | المبررات")
    evidence=field(rev,"Evidence references, separated by semicolons | الأدلة")
    decision=tk.StringVar(value="revise")
    ttk.Combobox(dec,textvariable=decision,values=("approve","revise","reject"),state="readonly").pack(fill="x")
    rationale=field(dec,"Human rationale | مبررات القرار البشري")
    output=tk.Text(root,state="disabled",wrap="word",height=10)
    status=tk.StringVar(value="Awaiting task | في انتظار المهمة")
    def perform(fn):
        try:
            result=fn()
            output.config(state="normal")
            output.delete("1.0","end")
            output.insert("1.0",json.dumps(result,ensure_ascii=False,indent=2))
            output.config(state="disabled")
            status.set(result.get("status",result.get("review_status","Recorded"))+" | Execution: NONE")
        except (ValueError,KeyError,TypeError,OSError) as exc:
            messagebox.showerror("Council | المجلس",str(exc),parent=root)
    ttk.Button(task,text="Convene | تسجيل المهمة",command=lambda:perform(lambda:workspace.convene({"id":ident.get(),"summary":summary.get(),"specialties":[r for r,v in roles.items() if v.get()]}))).pack(anchor="e")
    ttk.Button(rev,text="Submit review | تسجيل المراجعة",command=lambda:perform(lambda:workspace.submit_review({"reviewer":reviewer.get(),"position":position.get(),"reason":reason.get(),"evidence":[s.strip() for s in evidence.get().split(";") if s.strip()]}))).pack(anchor="e")
    ttk.Button(dec,text="Record decision | تسجيل القرار",command=lambda:perform(lambda:workspace.human_decision(decision.get(),rationale.get()))).pack(anchor="e")
    discussion = ttk.Frame(tabs, padding=12)
    tabs.insert(0, discussion, text="Local dialogue | الحوار المحلي")
    tabs.select(discussion)
    ttk.Label(discussion, text="Local answers from platform records | إجابات محلية من سجلات المنصة").pack(anchor="w")
    question = tk.StringVar(value=next(iter(QUESTIONS)))
    ttk.Combobox(discussion, textvariable=question, values=tuple(QUESTIONS), state="readonly").pack(fill="x", pady=6)

    def ask():
        perform(lambda: {"status": "LOCAL_ANSWER", "question": question.get(),
                         **workspace.answer(question.get())})

    ttk.Button(discussion, text="Ask Council | اسأل المجلس", command=ask).pack(side="left")
    ttk.Button(discussion, text="Open LS-RAMAN-01 | افتح مشروع رامان",
               command=lambda: open_workbench(root, project_id="LS-RAMAN-01")).pack(side="left", padx=8)

    def check_model():
        model = simpledialog.askstring('Local model | النموذج المحلي',
                                      'Exact installed Ollama tag | وسم النموذج المثبّت', parent=root)
        if not model:
            return
        model_button.state(['disabled'])
        status.set('Synthetic model check running | جارٍ اختبار النموذج ببيانات اصطناعية')
        result = Queue()

        def run():
            try:
                result.put(workspace.test_local_model(model))
            except ValueError:
                result.put({'status': 'INVALID_LOCAL_MODEL_TAG'})

        def poll():
            try:
                outcome = result.get_nowait()
            except Empty:
                root.after(100, poll)
                return
            model_button.state(['!disabled'])
            perform(lambda: outcome)

        Thread(target=run, daemon=True).start()
        root.after(100, poll)

    model_button = ttk.Button(discussion, text='Test local model | اختبر نموذجًا محليًا', command=check_model)
    model_button.pack(side="left")
    governance=ttk.Frame(tabs,padding=12)
    tabs.add(governance,text="Governance | الحوكمة")
    ttk.Label(governance,text="Offline safeguards | ضوابط العمل المحلي").pack(anchor="w")
    recipient=field(governance,"External recipient | المستشار الخارجي")
    ttk.Button(governance,text="Check disclosure | فحص الإفصاح",command=lambda:perform(lambda:workspace.prepare_consultation(recipient.get(),classification="PUBLIC",approved_fields=["task_id"]))).pack(anchor="e")
    receipt=field(governance,"Review run ID | معرف تشغيل المراجعة")
    ttk.Button(governance,text="Audit receipt | تدقيق المصدر",command=lambda:perform(lambda:workspace.audit_review_receipt({"task_id":workspace.snapshot()["task_id"],"reviewer":reviewer.get(),"position":position.get(),"reason":reason.get(),"evidence":[s.strip() for s in evidence.get().split(";") if s.strip()],"run_id":receipt.get()}))).pack(anchor="e")
    repair_json=field(governance,"Repair evidence JSON | سجل أدلة الإصلاح")
    ttk.Button(governance,text="Audit repair | تدقيق الإصلاح",command=lambda:perform(lambda:workspace.audit_repair(json.loads(repair_json.get())))).pack(anchor="e")
    from governance_catalog import DOCUMENTS, read_document
    from pathlib import Path
    repository=ttk.Frame(tabs,padding=12)
    tabs.add(repository,text="Documents | الحاكمية")
    ttk.Label(repository,text="Institutional governance repository | مستودع الحاكمية").pack(anchor="w")
    selected_document=tk.StringVar(value=DOCUMENTS[0])
    ttk.Combobox(repository,textvariable=selected_document,values=DOCUMENTS,state="readonly").pack(fill="x",pady=6)
    def show_document():
        try:
            record=read_document(Path(__file__).resolve().parent,selected_document.get())
            output.config(state="normal")
            output.delete("1.0","end")
            output.insert("1.0",record["text"])
            output.config(state="disabled")
            status.set("Approval not verified | SHA-256: "+record["sha256"])
        except (ValueError,OSError) as exc:
            messagebox.showerror("Governance | الحاكمية",str(exc),parent=root)
    ttk.Button(repository,text="Read original | قراءة الأصل",command=show_document).pack(anchor="e")
    files=ttk.Frame(root)
    files.pack(fill="x",padx=16)
    def save_session():
        path=filedialog.asksaveasfilename(parent=root,defaultextension=".json",filetypes=[("Council JSON","*.json")])
        if path:
            try:
                workspace.export(path)
                status.set("Session saved | تم الحفظ")
            except (OSError,ValueError,TypeError) as exc:
                messagebox.showerror("Council | المجلس",str(exc),parent=root)
    def restore_session():
        path=filedialog.askopenfilename(parent=root,filetypes=[("Council JSON","*.json")])
        if path:
            perform(lambda:workspace.restore(path))
    ttk.Button(files,text="Save session | حفظ الجلسة",command=save_session).pack(side="left")
    ttk.Button(files,text="Restore session | استعادة الجلسة",command=restore_session).pack(side="left",padx=8)
    ttk.Label(root,textvariable=status).pack(anchor="w",padx=16)
    output.pack(fill="both",expand=True,padx=16,pady=8)
    ttk.Label(root,text="Local files are not authenticated • No verified AI agents • No execution authorization").pack(pady=8)
    root.mainloop()

if __name__=="__main__":
    open_council()
