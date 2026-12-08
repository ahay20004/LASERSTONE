"""Exercise the existing local view using an installed Chromium binary."""

import argparse
from functools import partial
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from local_unified_view import build


class ProbeResult(HTMLParser):
    def __init__(self):
        super().__init__()
        self.reports = []

    def handle_starttag(self, tag, attrs):
        if tag == 'iframe' and 'data-report' in dict(attrs):
            self.reports.append(json.loads(dict(attrs)['data-report']))


class SilentServer(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chromium', type=Path, required=True)
    parser.add_argument('--mobile-package', type=Path)
    args = parser.parse_args()
    binary = args.chromium.resolve(strict=True)
    with TemporaryDirectory() as directory:
        temp = Path(directory)
        site = temp / 'site'
        if args.mobile_package:
            from mobile_acceptance import read_package

            _, files = read_package(args.mobile_package)
            site.mkdir()
            for name, data in files.items():
                (site / name).write_bytes(data)
        else:
            build(output_dir=site)
        script = (ROOT / 'tests/browser_controls_probe.js').read_text(encoding='utf-8')
        (site / 'probe.html').write_text(
            '<!doctype html><meta charset="utf-8"><iframe width="1200" height="700"></iframe>'
            '<iframe width="390" height="850"></iframe><script>' + script + '</script>', encoding='utf-8')
        with ThreadingHTTPServer(('127.0.0.1', 0), partial(SilentServer, directory=site)) as server:
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                result = subprocess.run([str(binary), '--headless', '--no-first-run', '--disable-background-networking',
                                         '--disable-component-update', '--disable-sync', '--no-proxy-server',
                                         '--disable-gpu', '--virtual-time-budget=7000', '--dump-dom',
                                         f'--user-data-dir={temp / "profile"}',
                                         f'http://127.0.0.1:{server.server_port}/probe.html'], capture_output=True,
                                        text=True, encoding='utf-8', errors='replace', timeout=45, check=True)
            finally:
                server.shutdown()
                worker.join()
    observations = ProbeResult()
    observations.feed(result.stdout)
    print(json.dumps(observations.reports, indent=2))
    return 0 if {item.get('width') for item in observations.reports} == {390, 1200} else 1


if __name__ == '__main__':
    raise SystemExit(main())
