"""Self-contained, escaped HTML and strict JSON from the same report dictionary."""
from html import escape
import json
from pathlib import Path
import config


def render_html(report):
    def e(value):
        return escape(str(value), quote=True)
    def percentage(value):
        return "Not assessed" if value is None else f"{value:.2f}%"
    batch = report.get("report_type") == "batch"
    summary = report if batch else report["summary"]
    images = report["images"] if batch else [report]
    sections = []
    for result in images:
        rows = []
        for onion in result.get("onions", []):
            defects = ", ".join(f'{d["class"]} ({d["confidence"]:.2f})' for d in onion["defects"]) or "None assigned"
            rows.append("<tr>" + "".join(f"<td>{e(v)}</td>" for v in (
                onion["id"], onion["type"], f'{onion["diameter_mm"]:.2f}',
                onion["size_status"], defects, onion["grade"] or "Review required", onion["reason"])) + "</tr>")
        review = ""
        if result.get("review_defects"):
            review = "<h4>Defects requiring review</h4><ul>" + "".join(
                f'<li>{e(d["class"])} | confidence {e(d["confidence"])} | {e(d["reason"])} | candidates {e(d["candidates"])}</li>'
                for d in result["review_defects"]) + "</ul>"
        calibration = result.get("size_calibration")
        caltext = (f'Reference: {calibration["width_mm"]} × {calibration["height_mm"]} mm; confidence '
                   f'{calibration["confidence"]}; physical dimensions confirmed: '
                   f'{calibration.get("physical_dimensions_confirmed", False)}' if calibration else "Calibration unavailable")
        sections.append(f'<section><h3>{e(result["image_name"])}</h3>'
                        f'<p><strong>{e(result["status"])}</strong> — {e(result["message"])}</p>'
                        f'<p>{e(caltext)}</p><div class="table"><table><thead><tr>'
                        '<th>ID</th><th>Type</th><th>Diameter (mm)</th><th>Size</th><th>Defects</th><th>Grade</th><th>Reason</th>'
                        f'</tr></thead><tbody>{"".join(rows)}</tbody></table></div>{review}</section>')
    coverage = (f'{report["successful_images"]}/{report["total_images"]} images assessed; '
                f'{report["not_assessable_images"]} not assessable; {report["error_images"]} errors'
                if batch else f'{summary["assessed_onion_count"]} assessed onions')
    counts = ", ".join(f"{name}: {count}" for name, count in summary["defect_counts"].items())
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>OnionAI Quality Report</title><style>
body{{font:16px system-ui,sans-serif;background:#f5f3f8;color:#241c30;margin:0}}
main{{max-width:1150px;margin:auto;padding:32px}}header{{background:#45275e;color:white;padding:28px;border-radius:14px}}
h1{{margin:0}}.cards{{display:flex;flex-wrap:wrap;gap:16px;margin:24px 0}}
.card,section{{background:white;border:1px solid #ded7e5;border-radius:10px;padding:20px}}.card{{flex:1;min-width:180px}}
.card strong{{display:block;font-size:28px}}section{{margin:18px 0}}table{{border-collapse:collapse;width:100%}}
td,th{{padding:10px;border-bottom:1px solid #ddd;text-align:left}}.table{{overflow-x:auto}}
small{{overflow-wrap:anywhere}}@media print{{body{{background:white}}main{{padding:0}}section{{break-inside:avoid}}}}
</style></head><body><main><header><h1>OnionAI</h1><p>SIH 2026 · PS 26031 · Digital Quality Report</p>
<strong>{e(report["status"])}</strong><p>{e(report["message"])}</p></header>
<p>{e(coverage)}</p><small>Report {e(report["report_id"])} · {e(report["timestamp"])}</small>
<div class="cards"><div class="card">Assessed onions<strong>{summary["assessed_onion_count"]}</strong></div>
<div class="card">Grade A · {summary["grade_a_count"]}<strong>{percentage(summary["grade_a_percentage"])}</strong></div>
<div class="card">URS · {summary["urs_count"]}<strong>{percentage(summary["urs_percentage"])}</strong></div></div>
<p>Assessed onions with defects (categories may overlap): {e(counts)}</p>
<p>Undersized: {summary["undersized_count"]} · Oversized: {summary["oversized_count"]}</p>
{"".join(sections)}
<footer><p>Prototype rules: {e(report["grading_rules"]["min_diameter_mm"])}–{e(report["grading_rules"]["max_diameter_mm"])} mm inclusive,
with no supported defect, qualifies as Grade A. URS includes out-of-range size or supported defects.
Only double_split damage, rot and sprouting are assessed; bruising and cuts are not assessed.
Percentages exclude unassessable onions. Unresolved defect association or unconfirmed physical reference dimensions withholds the image's grades.</p>
<p>Use the actual 50 × 50 mm reference, a fixed overhead camera, and onions/reference on the same plane.
Diameter is an image-based estimate; segmentation mAP does not establish millimetre accuracy.</p>
<small>Models: {e(json.dumps(report["models"]))} · Rule version: {e(report["grading_rules"]["version"])}</small></footer>
</main></body></html>"""


def save_reports(report, output_file=None):
    if output_file is None:
        prefix = "batch" if report.get("report_type") == "batch" else "image"
        output_file = config.REPORT_DIR / f'{prefix}_{report["report_id"]}.json'
    path = Path(output_file)
    if path.suffix.lower() != ".json":
        path = path.with_suffix(".json")
    # Render/validate before writing either artifact.
    payload = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)
    html = render_html(report)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(payload, encoding="utf-8")
    path.with_suffix(".html").write_text(html, encoding="utf-8")
    return {"json": str(path), "html": str(path.with_suffix(".html"))}
