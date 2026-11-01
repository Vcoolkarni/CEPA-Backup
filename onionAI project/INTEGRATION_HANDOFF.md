# OnionAI mobile integration handoff

SIH 2026 / PS 26031. API schema `1.0`, application `demo-1.0`.
The phone uploads images; the local PC performs inference. Neither model needs modification or retraining.

## Start the server

From the project root in PowerShell:

```powershell
.\.venv\Scripts\python.exe -B local_api.py --host 0.0.0.0 --port 8000
```

Keep this terminal running. Set the app's base URL to `http://<PC_LAN_IP>:8000`.
Use `ipconfig` on the PC to find its active Wi-Fi/Ethernet IPv4 address.
Do not use `0.0.0.0` or `127.0.0.1` as the phone's server address.

Both devices must be on a reachable LAN, with TCP 8000 allowed through the PC firewall
and no client isolation. The app must allow local plain-HTTP traffic.
Internet is unnecessary after server dependencies/checkpoints are installed.
No authentication, HTTPS, CORS/preflight handling, or public deployment support is implemented.
Native HTTP clients can use this contract; browser/WebView clients may need additional integration work.

| Method | Exact path | Response |
|---|---|---|
| GET | /health | HTTP 200: `{"status":"ready","service":"OnionAI","mode":"offline/local"}` |
| POST | /analyze | One image's JSON assessment |

No trailing slash or query parameters. There is no batch or report-download endpoint.
Health checks process availability, not model loading; models load on the first assessment.
The service processes one request at a time. The 30-second upload socket timeout is not an inference deadline.

## Upload one image

1. Capture/select a JPEG or PNG; preserve the original image and app-side ID locally.
2. Read the file as bytes and POST those bytes directly as the body.
3. Supply `Content-Length` equal to the byte count: 1 through 20,971,520 bytes (20 MiB).
   Use a fixed-length upload; chunked transfer is unsupported.
4. Send `Content-Type: image/jpeg` or `image/png`. The current server decodes the bytes and does not validate this header.
5. Send `X-OnionAI-Reference-Confirmed: true` only when the actual 50 x 50 mm reference was used.
   Otherwise omit it or send `false`. Do not hard-code true for all photos.

Do not send multipart form data, Base64, JSON, or a file path.
The reference declaration does not bypass detection. Use an overhead capture with separated onions,
even light, and the reference/onions on the same plane. Casual photos may be not assessable.

Example from the project root; replace the sample IP with the PC's address:

```powershell
curl.exe http://192.168.1.10:8000/health

curl.exe -X POST "http://192.168.1.10:8000/analyze" `
  -H "Content-Type: image/jpeg" `
  -H "X-OnionAI-Reference-Confirmed: true" `
  --data-binary "@Onion Segmentation.v7-full.yolov11/test/images/IMG_E4843_JPG.rf.e7225a32faf97260367aa209d95b43ad.jpg"
```

curl supplies Content-Length automatically. Responses use `application/json; charset=utf-8`.

## Response handling and display

Always parse the response body and check `status`; HTTP 200 alone does not mean grading succeeded.

| HTTP / body status | App behavior |
|---|---|
| 200 / success | Show assessed measurements, defects, grades and percentages |
| 200 / not_assessable | Show message/failure.code and recapture/review guidance; do not present a final grade |
| 422 / error | Show assessment error; retained full assessment envelope is available |
| 400, 404, 500 / error | Request-level envelope contains only status and message |
| Network failure or non-JSON body | Show connection/server error; tolerate HTML errors from unsupported methods |

Full assessment responses contain:
`schema_version, report_id, timestamp, models, grading_rules, image, image_name,
success, status, message, failure, onion_count, detected_onion_count, size_calibration,
onions, all_defects_detected, defect_detection_count, review_defects, review_required,
summary, reference_confirmed`.

`failure` is null on success or `{"code":"reference_missing","message":"..."}` on failure.
Common not-assessable codes: `no_segmentation_masks`, `reference_missing`, `no_onions`,
`invalid_reference_mask`, `invalid_onion_mask`, `calibration_unconfirmed`, `defect_review_required`.
Assessment error codes include `corrupt_image`, `invalid_image_path`, `inference_exception`.

Example request-level error (HTTP 400):

```json
{"status":"error","message":"Provide Content-Length between 1 byte and 20 MiB."}
```

| App display | JSON source and interpretation |
|---|---|
| Measured onion count | `onion_count`; may be positive when grading is withheld |
| Assessed onion count | `summary.assessed_onion_count`; denominator for grade percentages |
| Detected count | `detected_onion_count`; separate from measured/assessed count |
| Onion type and size | `onions[].type`, `diameter_mm`; display estimated mm rounded to 2 decimals |
| Size classification | `size_status`: undersized / within_range / oversized; corresponding booleans are explicit |
| Defects | `onions[].defects[]`: class, confidence, box, id, association_score; flags rotten/sprout/double_split |
| Damage | `damaged` means double_split only; no bruising/cut detection |
| Per-onion grade | `grade`: Grade A / URS / null; show `reason` |
| Grade A | `summary.grade_a_count`, `summary.grade_a_percentage` |
| URS | `summary.urs_count`, `summary.urs_percentage` |
| Defect totals | `summary.defect_counts`: assessed onions with rotten/sprout/double_split; categories may overlap |
| Unresolved defects | `review_defects[]`: id, class, confidence, box, reason, candidates[{onion_id, score}] |
| Traceability | `report_id`, UTC `timestamp`, `models`, `grading_rules` |

Show null percentages as **Not assessed**, never 0%. On unassessable images, retained measurements
are diagnostic; unconfirmed calibration means unverified size estimates.
Unresolved defects withhold the whole image's grades. No manual-review override exists.
`review_required` describes defect review, not every possible assessment failure.

Boxes are [x1, y1, x2, y2] in decoded image pixels; scale them to the displayed image.
Onion IDs are not necessarily consecutive. Confidence is a 0-1 value.
`all_defects_detected` and `defect_detection_count` describe supported detector predictions,
not graded onions; normal detector class "onion" is excluded.
`size_calibration` can be null; its physical_dimensions_confirmed field can be absent on early failures.

## JSON and HTML reports

The full successful schema/sample is [reports/demo_single.json](reports/demo_single.json);
the matching printable report is [reports/demo_single.html](reports/demo_single.html).
The API uses the same schema but replaces both image fields with `"uploaded-image"`.
Report IDs/timestamps change each call. The saved sample assesses one onion as URS (Grade A 0%, URS 100%).

The API automatically writes:

- `reports/image_<report_id>.json`
- `reports/image_<report_id>.html`

The app can display/export the returned JSON immediately and retain it using report_id.
**HTML is currently server-local: the API does not return HTML, a download URL, or report paths.**
For this demo, open the HTML on the PC or manually transfer the self-contained HTML file
to the phone for viewing. An in-app download button needs a future report-serving endpoint;
do not assume `/reports/...` exists.

Uploads are temporary and removed after processing; original filenames are not retained.
Retries create new reports; no idempotency key is implemented.

## Server files and CLI alternatives

Keep the six runtime modules: local_api.py, onion_pipeline.py, size_measurement.py,
quality_engine.py, config.py, reporting.py, plus these unchanged checkpoints:

- `runs/segmentation/onion_size_v1/weights/best.pt`
- `runs/detect/runs/sih_v2/yolov8n_4class_balanced/weights/best.pt`

Use the prepared venv or install [requirements-demo.txt](requirements-demo.txt) and its dependencies in advance.
Current setup: Python 3.13; Ultralytics 8.4.144, NumPy 2.5.2, OpenCV 5.0.0.93,
PyTorch 2.14.0, Torchvision 0.29.0. Runtime defaults to CPU; datasets are not needed.
Temporary storage and reports/ must be writable. Do not copy the venv as a portable installation.

```powershell
.\.venv\Scripts\python.exe onion_pipeline.py "Onion Segmentation.v7-full.yolov11\test\images\IMG_E4843_JPG.rf.e7225a32faf97260367aa209d95b43ad.jpg" --reference-confirmed --output reports/demo_single.json
.\.venv\Scripts\python.exe batch_grading.py real_images --output reports/demo_real_batch.json
```

CLI --output writes matching .json/.html files and overwrites the chosen filenames.
Batch percentages/counts are top-level; API single-image percentages/counts are inside summary.
The 45-65 mm grading range is a configurable prototype rule; physical diameter accuracy still needs
manual validation. Supported defects remain rot, sprouting and double_split.

## Verification at handoff

On 2026-09-10 at 10:45 UTC, the actual local_api.py process started with
`--host 0.0.0.0 --port 8000`. GET http://127.0.0.1:8000/health returned HTTP 200,
JSON content type, and the exact ready response above. The temporary verification server was stopped.
This verifies startup/loopback HTTP, not phone-to-PC firewall access or a new model inference run.
Prior regression/model results: [TEST_RESULTS.md](TEST_RESULTS.md).
Only this handoff document was added; application code and models were unchanged.
