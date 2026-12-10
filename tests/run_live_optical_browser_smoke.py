"""Exercise live optics buttons with an installed Chromium browser."""

import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from research_studio_v8.app import Handler, create_server
from tests.test_raman_evidence_review import write_fixture

COUNCIL_PROBE = Path(__file__).with_name("browser_council_probe.js").read_bytes()
LEGACY_PROBE = Path(__file__).with_name("browser_controls_probe.js").read_bytes()


PROBE = """
document.addEventListener('DOMContentLoaded', async () => {
  const cases = {
    vacuum_frequency: [['620'], 483.53622258, 'THz'],
    photon_energy: [['600'], 2.48140062, 'eV'],
    photon_energy_wavelength: [['620'], 1.99974514, 'eV'],
    linear_cavity_fsr: [['2', '25'], 0.299792458, 'GHz']
  };
  const language = document.getElementById('language-select');
  const report = {width: innerWidth, revision: document.getElementById('local-build-identity').dataset.revision,
                  calculations: []};
  try {
    const links = [...document.querySelectorAll('a[href^="#"]')];
    for (const link of links) {
      const target = link.getAttribute('href');
      if (!document.getElementById(target.slice(1))) throw new Error('Missing section: ' + target);
      link.click();
      if (location.hash !== target) throw new Error('Link did not open: ' + target);
    }
    report.activated_links = links.length;
    const studioLink = document.querySelector('#research-studio-v8 a');
    if (studioLink) {
      const response = await fetch(studioLink.href);
      const studio = new DOMParser().parseFromString(await response.text(), 'text/html');
      if (!response.ok || !studio.querySelector('form[method=post]') ||
          !studio.querySelector('a[href="/platform/"]')) throw new Error('Research Studio link failed');
      report.studio_verified = true;
    }
    for (const lang of ['en', 'ar']) {
      language.value = lang;
      language.dispatchEvent(new Event('change', {bubbles: true}));
      for (const [equation, [inputs, expected, unit]] of Object.entries(cases)) {
        const form = document.querySelector(`form[data-optical-calculator="${equation}"][lang="${lang}"]`);
        if (!form || !form.getClientRects().length) throw new Error('Visible calculator missing');
        [...form.querySelectorAll('input')].forEach((input, index) => { input.value = inputs[index]; });
        const output = form.querySelector('output');
        await new Promise((resolve, reject) => {
          const timeout = setTimeout(() => {observer.disconnect(); reject(new Error('No calculation'));}, 2500);
          const observer = new MutationObserver(() => {
            if (!output.dataset.state) return;
            clearTimeout(timeout);
            observer.disconnect();
            resolve();
          });
          observer.observe(output, {attributes: true});
          form.querySelector('button').click();
        });
        const [value, resultUnit] = output.textContent.split(' ');
        if (output.dataset.state !== 'success' || resultUnit !== unit || !(Math.abs(Number(value) - expected) < 1e-7)) {
          throw new Error('Unexpected optical result for ' + equation);
        }
        report.calculations.push({lang, equation, value, unit});
      }
    }
    report.council = await verifyCouncil();
    report.intelligence = await verifyIntelligence();
    report.exercised_controls = (await probe(window.frameElement)).exercised_controls;
  } catch (error) {
    report.error = String(error);
  }
  window.parent.document.body.dataset.opticalReport = JSON.stringify(report);
});
"""


class FramedPlatformFixture(Handler):
    def do_GET(self):
        if self.permits_local_request("/probe"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(
                f'<!doctype html><body><iframe width="{self.server.probe_width}" '
                'height="850" src="/platform/"></iframe></body>'.encode()
            )
        else:
            super().do_GET()

    def send_header(self, name, value):
        # Fixture only. Production forbids all framing.
        if name == "Content-Security-Policy" and "script-src" in value:
            value = value.replace("frame-ancestors 'none'", "frame-ancestors 'self'")
        super().send_header(name, value)


class ResultParser(HTMLParser):
    report = None

    def handle_starttag(self, tag, attrs):
        if tag == "body" and "data-optical-report" in dict(attrs):
            self.report = json.loads(dict(attrs)["data-optical-report"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium", type=Path, required=True)
    args = parser.parse_args()
    binary = args.chromium.resolve(strict=True)
    reports = []
    for width, synthetic in ((1200, False), (390, True)):
        with create_server(platform=True, synthetic_only=synthetic) as server, TemporaryDirectory() as directory:
            server.RequestHandlerClass = FramedPlatformFixture
            server.probe_width = width
            server.browser_council.research_root = Path(directory).resolve() / "synthetic-projects"
            server.browser_council.intelligence.root = server.browser_council.research_root
            if not synthetic:
                write_fixture(server.browser_council.research_root)
            actions = []
            dispatch = server.browser_council.dispatch
            def record_action(payload):
                actions.append(payload["action"])
                return dispatch(payload)
            server.browser_council.dispatch = record_action
            path = "/platform/welcome-language.js"
            script, content_type = server.platform_assets[path]
            server.platform_assets[path] = script + COUNCIL_PROBE + LEGACY_PROBE + PROBE.encode(), content_type
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                result = subprocess.run([
                    str(binary), "--headless", "--no-first-run", "--disable-background-networking",
                    "--disable-component-update", "--disable-sync", "--no-proxy-server", "--disable-gpu",
                    "--virtual-time-budget=22000", "--dump-dom",
                    f"--user-data-dir={directory}", f"http://127.0.0.1:{server.server_port}/probe",
                ], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, check=True)
            except subprocess.TimeoutExpired:
                print(f"Chromium timeout at {width} CSS pixels, recent actions: {actions[-16:]}", file=sys.stderr)
                raise
            finally:
                server.shutdown()
                worker.join()
            observation = ResultParser()
            observation.feed(result.stdout)
            report = observation.report or {"error": "Browser did not complete the optical probe"}
            reports.append(dict(report, requested_width=width, synthetic=synthetic))
    print(json.dumps(reports, indent=2))
    return 0 if all(len(report.get("calculations", [])) == 8 and report.get("activated_links", 0) > 0
                    and "decision" in report.get("council", ())
                    and "evidence" in report.get("intelligence", ())
                    and report.get("exercised_controls", 0) > 0
                    and report.get("studio_verified", False) != report["synthetic"]
                    and report.get("width") == report["requested_width"] for report in reports) else 1


if __name__ == "__main__":
    raise SystemExit(main())
