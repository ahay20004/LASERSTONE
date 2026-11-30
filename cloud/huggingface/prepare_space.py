"""Prepare an isolated Hugging Face static Space folder without publishing anything."""
from pathlib import Path
import argparse
import shutil
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "cloud" / "site"
README = Path(__file__).resolve().parent / "README.md"
ASSETS = ("index.html", "style.css", "i18n.js", "icon.svg", "manifest.webmanifest", "laserstone-192.png", "laserstone-512.png")
FORBIDDEN = ("_headers",)

def main():
    parser = argparse.ArgumentParser(description="Stage a static LASERSTONE Space (no upload).")
    parser.add_argument("--output", required=True, help="New or existing empty directory outside the source site")
    args = parser.parse_args()
    out = Path(args.output).expanduser().resolve()
    if out == SITE.resolve() or SITE.resolve() in out.parents or ROOT.resolve() == out:
        parser.error("Choose a separate staging directory.")
    if out.exists() and any(out.iterdir()):
        parser.error("Output directory must be empty to avoid overwriting other work.")
    out.mkdir(parents=True, exist_ok=True)
    for name in ASSETS:
        source = SITE / name
        if not source.is_file():
            parser.error(f"Missing source asset: {source}")
        shutil.copy2(source, out / name)
    # Build a public-only derivative. The original university source stays intact.
    html_path = out / "index.html"
    html = html_path.read_text(encoding="utf-8")
    html, count = re.subn(
        r'<section id="university-campus"[^>]*>.*?</section>',
        "", html, count=1, flags=re.DOTALL,
    )
    if count != 1:
        parser.error("Expected exactly one university section; refusing release")
    html = re.sub(r'<a\s+href="#university-campus"[^>]*>.*?</a>', "", html)
    # Shared agent cards must not inherit private campus identifiers.
    html = html.replace('class="campus-building"', 'class="agent-role-card"')
    html_path.write_text(html, encoding="utf-8")

    js_path = out / "i18n.js"
    js = js_path.read_text(encoding="utf-8")
    js = "".join(
        line for line in js.splitlines(keepends=True)
        if not re.match(r'\s*"(?:navCampus|missionCampus|campus[A-Za-z0-9]+)"\s*:', line)
    )
    js_path.write_text(js, encoding="utf-8")

    css_path = out / "style.css"
    css = css_path.read_text(encoding="utf-8")
    # University CSS consists of ordinary flat selector blocks. Fail closed
    # if the expected shape changes; never publish an unreviewed CSS variant.
    start_marker = "/* University campus:"
    end_marker = "/* Clear, keyboard-accessible active navigation"
    if css.count(start_marker) != 1 or css.count(end_marker) != 1:
        parser.error("University CSS boundary changed; refusing release")
    css = css[:css.index(start_marker)] + css[css.index(end_marker):]
    css = css.replace(".research-link:hover,.campus-building a:hover", ".research-link:hover")
    css = css.replace(".research-link:focus-visible,.campus-building a:focus-visible", ".research-link:focus-visible")
    css += ("\n.agent-role-card{padding:22px;border:1px solid #cbdfe7;"
            "background:#f0f8fa;border-radius:16px;margin-bottom:12px}"
            "\n.agent-role-card h3{margin:8px 0}"
            "\n.agent-role-card p{margin:0 0 12px;color:#526c7c;font-size:14px}")
    css_path.write_text(css, encoding="utf-8")

    private_markers = {
        "index.html": ("university-campus", "navCampus", "missionCampus", "campusB1"),
        "i18n.js": ("navCampus", "missionCampus", "campusTitle", "campusB1", "campusD7"),
        "style.css": (".campus-sky", ".campus-building", ".campus-section"),
    }
    leaks = [
        f"{name}: {marker}"
        for name, markers in private_markers.items()
        for marker in markers
        if marker in (out / name).read_text(encoding="utf-8")
    ]
    if leaks:
        parser.error("Owner-only university content in staged public preview: " + "; ".join(leaks))
    shutil.copy2(README, out / "README.md")
    print(f"Prepared {out} with {len(ASSETS)} public assets and Space README.")
    print("Not deployed. Review staged contents and IP/security clearance before upload.")
    print("Note: provider-specific HTTP headers from _headers are NOT applied by this static Space.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
