"""Synchronize public resonator markup and animation from the Windows builder."""
import argparse
from pathlib import Path

SITE = Path(__file__).resolve().parent / "site"


def synchronize(source, check):
    local = source.read_text(encoding="utf-8")
    drawing_start = local.index('<svg class="laser-scene"')
    drawing_end = local.index('<div data-welcome-lang="en"', drawing_start)
    drawing = local[drawing_start:drawing_end].strip()
    animation_start = local.index("  // Decorative visualization only:")
    animation_end = local.index("  selector.addEventListener('change', updateWelcome);", animation_start)
    animation = local[animation_start:animation_end].rstrip()
    style = "\n".join(
        line.replace("#laserstone-welcome", ".public-resonator")
        for line in local.splitlines()
        if line.startswith(("@keyframes laser-", "#laserstone-welcome .beam",
                            "#laserstone-welcome .pump", "#laserstone-welcome .gain",
                            "#laserstone-welcome .laser-mirror", "#laserstone-welcome .laser-output",
                            "@media(prefers-reduced-motion:reduce){#laserstone-welcome"))
    )
    update("index.html", '<figure class="public-resonator">', "</figure>", drawing, check)
    update("i18n.js", "// BEGIN SHARED RESONATOR", "// END SHARED RESONATOR",
           "document.addEventListener('DOMContentLoaded', () => {\n" + animation + "\n});", check)
    update("style.css", "/* BEGIN SHARED RESONATOR */", "/* END SHARED RESONATOR */", style, check)


def update(name, start, end, block, check):
    path = SITE / name
    original = path.read_text(encoding="utf-8")
    before, old = original.split(start, 1)
    _, after = old.split(end, 1)
    revised = before + start + "\n" + block + "\n" + end + after
    if check:
        if original != revised:
            raise SystemExit(f"Update generated resonator block in {name}")
    elif original != revised:
        path.write_text(revised, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Reviewed local_unified_view.py")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    synchronize(args.source, args.check)
