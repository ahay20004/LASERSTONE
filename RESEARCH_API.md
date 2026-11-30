# LASERSTONE research API draft

The existing single-owner pilot exposes `POST /analyze`. This draft records the
current contract for integration tests. The service operator supplies the HTTPS
base URL after release approval.

## Request

Pilot clients send HTTP Basic credentials for the `owner` account and a JSON
object with `Content-Type: application/json`. The UTF-8 request body must be
between 1 and 65,536 bytes. Use synthetic records during initial integration.

```json
{
  "photochemcad_id": "synthetic",
  "name": "Synthetic test record",
  "source_url": "https://example.org",
  "lambda_abs_nm": 476,
  "lambda_em_nm": 510
}
```

Wavelengths use nm. The adapter also accepts `epsilon_M_cm` in M⁻¹ cm⁻¹ and
`phi_f` as a fraction from zero to one when the source supports those quantities.

## Responses

| Status | Meaning |
| --- | --- |
| 200 | JSON report with `evidence`, `compatibility`, `decision`, `trace`, `interpretation`, `output` and `validation_scope`. |
| 400 | JSON error for an invalid request or evidence record. |
| 401 | Plain-text response with a Basic authentication challenge. |
| 503 | Plain-text response when pilot access is unconfigured. |

`validation_scope` is `SPECTRAL_EVIDENCE_ONLY`. Consumers should use the
reported evidence and decision fields when assessing suitability for further
analysis. Successful HTTP processing does not establish laser gain or validate
an experiment. The pilot returns `Cache-Control: no-store`. This draft covers
one owner account and the existing spectral evidence route.

Regression command: `python -m unittest test_development7_cloud`.
