"""Render the interactive Council inside the generated local platform only."""

from html import escape
from pathlib import Path

from agent_council import ROLES
from council_browser import SYNTHETIC_DOCUMENTS
from council_workspace import QUESTIONS
from governance_catalog import DOCUMENTS
from local_research_workbench import PROJECT_IDS
from scientific_intelligence_workspace import LOCAL_OPERATIONS


ROOT = Path(__file__).resolve().parent
ROLE_LABELS = {
    "physics": "الفيزياء",
    "evidence": "الأدلة",
    "software": "البرمجيات",
    "numerical": "التحقق العددي",
    "security": "الأمان",
    "research": "البحث العلمي",
}


def options(values):
    return "".join(f'<option value="{escape(value)}">{escape(value)}</option>' for value in values)


def render_intelligence(synthetic, questions, *, uai_acceptance=False):
    template = (ROOT / "local_intelligence_panel.html").read_text(encoding="utf-8")
    context = "" if synthetic else """
  <form data-intelligence-form="import">
    <label class="council-field">ملف سياق محلي JSON / Local context JSON<input name="file" type="file" accept=".json,application/json" required></label>
    <label><input type="checkbox" name="consent" required> أوافق على الاستيراد المحلي / I authorize local import</label>
    <button>استورد النص المحدد / Import selected text</button>
  </form>
  <button type="button" data-intelligence="decision">اربط قرار المجلس الحالي / Link current Council decision</button>
  <form data-intelligence-form="provider_preview">
    <label class="council-field">طلب موافقة Codex محدد محليًا / Selected Codex approval JSON<textarea name="request" maxlength="16000" required></textarea></label>
    <label><input type="checkbox" name="consent" required> أوافق على المعاينة المحلية / I authorize local preview</label>
    <button>عاين الطلب محليًا / Preview request offline</button>
    <output id="intelligence-provider-preview" aria-live="polite"></output>
  </form>
  <a href="#council-projects">مشروعات وإيصالات علمية / Projects and evidence receipts</a>
  <a href="/research-studio/">استوديو الأبحاث / Research Studio</a>"""
    owner_access = "" if synthetic and not uai_acceptance else """
  <form data-intelligence-form="auth" method="post" novalidate>
    <label class="council-field">رمز المالك / Owner token<input type="password" name="token" required maxlength="256" autocomplete="off" aria-describedby="intelligence-auth-status"></label>
    <button type="submit">افتح سجل المالك / Unlock owner dialogue</button>
    <p id="intelligence-auth-status" role="status" aria-live="polite">أدخل رمز المالك لفتح السجل / Enter the owner token to unlock.</p>
  </form>"""
    if not synthetic:
        context += """
  <form data-intelligence-form="issue">
    <label><input type="checkbox" name="consent" required>أوافق على قراءة حالة GitHub Issue #53 / Authorize read-only status lookup</label>
    <button>اقرأ حالة Issue #53 / Read issue status</button>
  </form>"""
    operations = []
    for identifier, label in LOCAL_OPERATIONS.items():
        if synthetic and identifier != "optical_fixture":
            continue
        scope = ' data-project="LS-RAMAN-01" disabled' if identifier == "raman_evidence" else ""
        operations.append(f'<option value="{identifier}"{scope}>{escape(label)}</option>')
    replacements = {
        "WORKSPACES": options(("general",) if synthetic else ("general", *PROJECT_IDS)),
        "WORKSPACE_QUESTIONS": questions,
        "OPERATIONS": "".join(operations),
        "PRIVATE_CONTEXT": context,
        "OWNER_ACCESS": owner_access,
    }
    for key, value in replacements.items():
        template = template.replace("{{" + key + "}}", value)
    return template


def render_council(synthetic, *, uai_acceptance=False):
    roles = "".join(
        f'<button type="button" data-role="{role}" aria-pressed="false">{ROLE_LABELS[role]} · {escape(details[0])}</button>'
        for role, details in ROLES.items()
    )
    projects = "" if synthetic else f"""
<details id="council-projects"><summary>المشروعات والاستئناف / Projects and sessions</summary>
  <label class="council-field">المشروع المسجل / Registered project<select id="council-project">{options(PROJECT_IDS)}</select></label>
  <button type="button" data-command="open_project">افتح المشروع / Open project</button>
  <label class="council-field">إيصال من الذاكرة العلمية / Scientific memory receipt<select id="council-memory-receipt"></select></label>
  <button type="button" data-command="attach">أدرج في أدلة المراجعة / Attach to review</button>
  <label class="council-field">جلسة محفوظة / Saved session<select id="council-session-file"></select></label>
  <button type="button" data-command="resume">استأنف الجلسة / Resume session</button>
  <button type="button" data-command="save_project">احفظ في المشروع / Save to project</button>
  <form data-action="restore">
    <label class="council-field">استعادة سجل المجلس المحلي / Restore local Council JSON<input name="file" type="file" accept=".json,application/json" required></label>
    <button>استعد الملف المحدد / Restore selected file</button>
  </form>
  <a href="/research-studio/">افتح استوديو الأبحاث / Open Research Studio</a>
</details>"""
    model = "" if synthetic else """
    <form data-action="model">
      <label class="council-field">وسم نموذج Ollama المحلي المعتمد / Approved local Ollama tag<input name="model" maxlength="130" required></label>
      <button>اختبار اصطناعي للنموذج / Synthetic model check</button>
    </form>"""
    template = (ROOT / "local_council_panel.html").read_text(encoding="utf-8")
    questions = options(question for question, topic in QUESTIONS.items()
                        if not synthetic or topic in {"engines", "reviews"})
    values = {
        "SYNTHETIC": str(synthetic).lower(),
        "SCOPE": "وضع قبول بمدخلات اصطناعية فقط. / Synthetic acceptance only." if synthetic else "",
        "ROLES": roles,
        "QUESTIONS": questions,
        "INTELLIGENCE": render_intelligence(synthetic, questions, uai_acceptance=uai_acceptance),
        "DOCUMENTS": options(SYNTHETIC_DOCUMENTS if synthetic else DOCUMENTS),
        "MODEL": model,
        "PROJECTS": projects,
        "RESEARCH": "" if synthetic else (ROOT / "local_research_workflow_panel.html").read_text(encoding="utf-8-sig"),
    }
    for key, value in values.items():
        template = template.replace("{{" + key + "}}", value)
    return template
