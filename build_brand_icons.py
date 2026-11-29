"""Generate desktop and mobile icons from the reviewed SVG; explicit build only."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "local_unified_site"

def generate(destination):
    import cairosvg
    from PIL import Image
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    for size in (48, 180, 192, 512, 1024):
        cairosvg.svg2png(url=str(SOURCE / "icon.svg"), write_to=str(destination / f"icon-{size}.png"), output_width=size, output_height=size)
    with Image.open(destination / "icon-512.png") as image:
        image.save(destination / "LASERSTONE.ico", sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
    return destination

if __name__ == "__main__":
    generate(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT / "laserstone_unified_local")
