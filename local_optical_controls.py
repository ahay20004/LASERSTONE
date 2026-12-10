"""Input contract shared by the browser view and the local scientific engine."""

from html import escape
import re

from scientific_workspace import build_workspace


PLATFORM_VERSION = "V1"
CASES = {
    "vacuum_frequency": ({"vacuum_wavelength": (532, "nm")}, "THz"),
    "photon_energy": ({"frequency": (500, "THz")}, "eV"),
    "photon_energy_wavelength": ({"vacuum_wavelength": (532, "nm")}, "eV"),
    "linear_cavity_fsr": ({"group_index": (1.5, "1"), "cavity_length": (10, "cm")}, "GHz"),
}
LABELS = {
    "vacuum_wavelength": ("Vacuum wavelength", "الطول الموجي في الفراغ"),
    "frequency": ("Frequency", "التردد"),
    "group_index": ("Group index", "معامل انكسار المجموعة"),
    "cavity_length": ("Cavity length", "طول التجويف"),
}
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?")


def render_form(identifier, language):
    fields, _ = CASES[identifier]
    labels = [
        f'<label>{escape(LABELS[key][language == "ar"])} ({escape(unit)}) '
        f'<input name="{key}" type="number" inputmode="decimal" step="any" '
        f'value="{value}" required></label>'
        for key, (value, unit) in fields.items()
    ]
    title = "احسب" if language == "ar" else "Calculate"
    return (
        f'<form data-optical-calculator="{identifier}" lang="{language}" style="display:grid;gap:12px">'
        + "".join(labels)
        + f'<button type="submit">{title}</button><output aria-live="polite" dir="auto"></output></form>'
    )


def calculate(payload, revision):
    if not isinstance(payload, dict) or set(payload) != {"equation", "language", "values", "revision"}:
        raise ValueError("Invalid calculation request")
    if payload["revision"] != revision:
        raise ValueError("Revision mismatch")
    identifier, language, values = payload["equation"], payload["language"], payload["values"]
    if not isinstance(identifier, str) or identifier not in CASES or language not in ("ar", "en"):
        raise ValueError("Unknown calculation")
    fields, output_unit = CASES[identifier]
    if not isinstance(values, dict) or set(values) != set(fields):
        raise ValueError("Invalid calculation inputs")
    if any(not isinstance(value, str) or len(value) > 32 or not NUMBER.fullmatch(value)
           for value in values.values()):
        raise ValueError("Invalid numeric input")
    inputs = {key: {"value": values[key], "unit": unit} for key, (_, unit) in fields.items()}
    result = build_workspace(identifier, inputs, language=language, output_unit=output_unit)["shared_result"]
    return {
        "revision": revision,
        "equation": identifier,
        "value": result["result"]["display_value"],
        "unit": result["result"]["unit"],
        "scientific_validation": False,
    }


CONTROLS_SCRIPT = """
for (const form of document.querySelectorAll('[data-optical-calculator]')) {
  const output = form.querySelector('output');
  const button = form.querySelector('button');
  const revision = document.getElementById('local-build-identity').dataset.revision;
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    button.disabled = true;
    output.removeAttribute('data-state');
    output.textContent = form.lang === 'ar' ? 'جارٍ الحساب…' : 'Calculating…';
    try {
      const response = await fetch('./calculate', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          equation: form.dataset.opticalCalculator,
          language: form.lang,
          values: Object.fromEntries(new FormData(form)),
          revision
        })
      });
      if (!response.ok) throw new Error('Calculation failed');
      const result = await response.json();
      if (result.revision !== revision || result.equation !== form.dataset.opticalCalculator) {
        throw new Error('Calculation revision mismatch');
      }
      output.textContent = result.value + ' ' + result.unit;
      output.dataset.state = 'success';
    } catch {
      output.textContent = form.lang === 'ar'
        ? 'تعذر الحساب. تحقق من القيم وأعد تحميل الصفحة.'
        : 'Calculation failed. Check the values and reload the page.';
      output.dataset.state = 'error';
    } finally {
      button.disabled = false;
    }
  });
}
"""
