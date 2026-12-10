"""Render the interactive Council inside the generated local platform only."""

from html import escape
from pathlib import Path

from agent_council import ROLES
from council_browser import SYNTHETIC_DOCUMENTS
from council_workspace import QUESTIONS
from governance_catalog import DOCUMENTS
from local_research_workbench import PROJECT_IDS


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


def render_council(synthetic):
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
    values = {
        "SYNTHETIC": str(synthetic).lower(),
        "SCOPE": "وضع قبول بمدخلات اصطناعية فقط. / Synthetic acceptance only." if synthetic else "",
        "ROLES": roles,
        "QUESTIONS": options(question for question, topic in QUESTIONS.items()
                             if not synthetic or topic in {"engines", "reviews"}),
        "DOCUMENTS": options(SYNTHETIC_DOCUMENTS if synthetic else DOCUMENTS),
        "MODEL": model,
        "PROJECTS": projects,
    }
    for key, value in values.items():
        template = template.replace("{{" + key + "}}", value)
    return template
