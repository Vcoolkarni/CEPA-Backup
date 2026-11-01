"""Local-only human review dashboard for CEPA onion-plant disease images.

Serves generated review derivatives and writes only review-decision CSVs. Bind
is fixed to 127.0.0.1; it does not expose source ZIPs or train models.
"""

from __future__ import annotations

import csv
import io
import json
import os
import tempfile
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "queue_reviews.csv"
AUTOMATED = ROOT.parent / "automated"
BATCH = AUTOMATED / "batch_review"
PILOT = AUTOMATED / "pilot_review"
PILOT_CSV = PILOT / "pilot_reviews.csv"
FIELDS = ["queue", "image_id", "class_id", "disease_class", "source_ids", "source",
          "annotation_count", "issue_description", "image_path", "contact_sheet",
          "attribution", "license_declared", "review_status", "reviewer_decision",
          "reviewer", "reviewer_notes", "correction_requirements", "reviewed_at"]
DECISIONS = {"Approved", "Needs Correction", "Rejected", "Uncertain"}
QUEUES = {"main", "mixed-format", "recoverability"}
LOCK = threading.Lock()


def focused_data():
    with (AUTOMATED / "focused_human_queue.csv").open(encoding="utf-8-sig", newline="") as f:
        focused = list(csv.DictReader(f))
    groups = {g["image_id"]: g for g in json.loads(
        (AUTOMATED / "group_findings.json").read_text(encoding="utf-8"))["groups"]}
    originals = {g["image_id"]: g for g in json.loads(
        (BATCH / "manifest.json").read_text(encoding="utf-8"))}
    return focused, groups, originals


def severity(group):
    flags = group.get("issue_counts", {})
    if any(flags.get(k, 0) for k in ("conflicting_class_assignments", "cross_class_box_overlap",
                                    "out_of_bounds_box", "malformed_label", "image_decode_failure")):
        return "critical"
    if any(flags.get(k, 0) for k in ("very_high_same_class_overlap", "near_duplicate_same_class_boxes",
                                    "large_box", "background_like_box_proxy", "severe_image_quality_proxy")):
        return "high"
    return "moderate"


def joined_focused():
    focused, groups, originals = focused_data()
    with LOCK:
        decisions = {(r["queue"], r["image_id"], r["class_id"]): r for r in read_rows()}
    by_group = {}
    for row in focused:
        key = (row["queue"], row["image_id"], row["class_id"])
        decision = decisions.get(key)
        if decision is None:
            raise ValueError(f"Focused row missing from decision CSV: {key}")
        gid = row["image_id"]
        group = groups[gid]
        if gid not in by_group:
            by_group[gid] = {"image_id": gid, "queue": row["queue"],
                             "severity": severity(group), "findings": group,
                             "original": "/batch_original/" + Path(originals[gid]["original_path"]).name,
                             "annotated": "/" + decision["image_path"], "rows": []}
        by_group[gid]["rows"].append({**row, "reviewer_decision": decision["reviewer_decision"],
                                       "reviewer": decision["reviewer"],
                                       "reviewer_notes": decision["reviewer_notes"],
                                       "correction_requirements": decision["correction_requirements"],
                                       "reviewed_at": decision["reviewed_at"]})
    return list(by_group.values())


def pilot_ids():
    return {g["image_id"]: g for g in json.loads((PILOT / "pilot_queue.json").read_text(encoding="utf-8"))}


def joined_pilot():
    selected = pilot_ids()
    with LOCK:
        pilot_rows = {(r["queue"], r["image_id"], r["class_id"]): r for r in read_rows(PILOT_CSV)}
    groups = []
    for group in joined_focused():
        gid = group["image_id"]
        if gid not in selected:
            continue
        group["pilot_category"] = selected[gid]["pilot_category"]
        group["primary_class"] = selected[gid]["primary_class"]
        for row in group["rows"]:
            key = (row["queue"], gid, row["class_id"])
            stored = pilot_rows.get(key)
            if stored is None:
                raise ValueError(f"Pilot decision row missing: {key}")
            for field in ("reviewer_decision", "reviewer", "reviewer_notes",
                          "correction_requirements", "reviewed_at"):
                row[field] = stored[field]
        groups.append(group)
    order = {gid: i for i, gid in enumerate(selected)}
    return sorted(groups, key=lambda group: order[group["image_id"]])


def update_focused_decisions(payload, pilot=False):
    changes = payload.get("changes")
    if not isinstance(changes, list) or not changes or len(changes) > 7:
        raise ValueError("Submit one image's explicitly changed class rows")
    reviewer = str(payload.get("reviewer", "")).strip()
    if not reviewer or len(reviewer) > 200:
        raise ValueError("Enter a reviewer name")
    focused, _, _ = focused_data()
    allowed = {(r["queue"], r["image_id"], r["class_id"]) for r in focused}
    if pilot:
        selected = set(pilot_ids())
        allowed = {key for key in allowed if key[1] in selected}
    keys = []
    for change in changes:
        key = (str(change.get("queue", "")), str(change.get("image_id", "")),
               str(change.get("class_id", "")))
        if key not in allowed or key in keys:
            raise ValueError("Invalid or duplicate focused review row")
        if change.get("reviewer_decision") not in DECISIONS:
            raise ValueError("Choose an explicit decision for each changed row")
        for field in ("reviewer_notes", "correction_requirements"):
            if len(str(change.get(field, ""))) > 4000:
                raise ValueError("Notes are too long")
        keys.append(key)
    if len({k[1] for k in keys}) != 1:
        raise ValueError("Save one image group at a time")
    with LOCK:
        path = PILOT_CSV if pilot else CSV_PATH
        rows = read_rows(path)
        indexed = {(r["queue"], r["image_id"], r["class_id"]): r for r in rows}
        if not all(key in indexed for key in keys):
            raise ValueError("Review row missing from decision CSV")
        for key, change in zip(keys, changes):
            indexed[key].update({"review_status": "Reviewed",
                                 "reviewer_decision": change["reviewer_decision"],
                                 "reviewer": reviewer,
                                 "reviewer_notes": str(change.get("reviewer_notes", "")).strip(),
                                 "correction_requirements": str(change.get("correction_requirements", "")).strip(),
                                 "reviewed_at": datetime.now(timezone.utc).isoformat()})
        save_rows(rows, path)
    return len(changes)


def read_rows(path=None):
    with (path or CSV_PATH).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def save_rows(rows, path=None):
    # Atomic replacement of the *derived decision CSV only*.
    path = path or CSV_PATH
    handle = tempfile.NamedTemporaryFile("w", encoding="utf-8-sig", newline="",
                                         dir=path.parent, prefix=".review_decisions_", suffix=".tmp", delete=False)
    try:
        with handle as f:
            writer = csv.DictWriter(f, FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        os.replace(handle.name, path)
    finally:
        if os.path.exists(handle.name):
            os.unlink(handle.name)


class Handler(BaseHTTPRequestHandler):
    def send_json(self, value, status=200):
        data = json.dumps(value).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = unquote(urlsplit(self.path).path)
        if path in {"/api/batch-review", "/api/pilot-review"}:
            try:
                groups = joined_pilot() if path == "/api/pilot-review" else joined_focused()
                return self.send_json({"groups": groups, "decisions": sorted(DECISIONS)})
            except (OSError, ValueError, KeyError) as exc:
                return self.send_json({"error": str(exc)}, 500)
        if path in {"/api/batch-export", "/api/pilot-export"}:
            try:
                groups = joined_pilot() if path == "/api/pilot-export" else joined_focused()
            except (OSError, ValueError, KeyError) as exc:
                return self.send_json({"error": str(exc)}, 500)
            fields = ["image_id", "queue", "severity", "class_id", "disease_class", "source_ids",
                      "pilot_category", "primary_class", "attribution", "license_declared",
                      "suggested_decision", "detected_issues", "reason", "reviewer_decision",
                      "reviewer", "reviewer_notes", "correction_requirements", "reviewed_at"]
            out = io.StringIO()
            writer = csv.DictWriter(out, fields, extrasaction="ignore")
            writer.writeheader()
            for group in groups:
                for row in group["rows"]:
                    writer.writerow({**row, "severity": group["severity"],
                                     "pilot_category": group.get("pilot_category", ""),
                                     "primary_class": group.get("primary_class", ""),
                                     "attribution": "; ".join(group["findings"]["attribution"]),
                                     "license_declared": group["findings"]["license_declared"]})
            data = out.getvalue().encode("utf-8-sig")
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            filename = "cepa_pilot_review_summary.csv" if path == "/api/pilot-export" else "cepa_focused_review_summary.csv"
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return self.wfile.write(data)
        if path == "/api/data":
            with LOCK:
                rows = read_rows()
            return self.send_json({"rows": rows, "decisions": sorted(DECISIONS)})
        if path == "/api/automated":
            suggestions_path = AUTOMATED / "automated_suggestions.csv"
            summary_path = AUTOMATED / "summary.json"
            if not suggestions_path.is_file() or not summary_path.is_file():
                return self.send_json({"error": "Run automated quality screen first"}, 404)
            with suggestions_path.open(encoding="utf-8-sig", newline="") as f:
                suggestions = list(csv.DictReader(f))
            return self.send_json({"suggestions": suggestions,
                                   "summary": json.loads(summary_path.read_text(encoding="utf-8"))})
        if path == "/":
            path = "/dashboard.html"
        # Serve only known review files under the review directory.
        if not (path in {"/dashboard.html", "/batch_review.html", "/pilot_review.html"} or path.startswith("/annotated/") or
                path.startswith("/contact_sheets/") or path.startswith("/recoverability/") or
                path.startswith("/batch_original/")):
            return self.send_error(404)
        target = ((BATCH / "original" / path.split("/", 2)[2]) if path.startswith("/batch_original/")
                  else ROOT / ("batch_review.html" if path == "/pilot_review.html" else path.lstrip("/"))).resolve()
        allowed_root = (BATCH / "original").resolve() if path.startswith("/batch_original/") else ROOT
        if not target.is_relative_to(allowed_root) or not target.is_file() or target.suffix.lower() not in {".html", ".jpg", ".jpeg", ".png"}:
            return self.send_error(404)
        mime = "text/html; charset=utf-8" if target.suffix == ".html" else ("image/png" if target.suffix.lower() == ".png" else "image/jpeg")
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store" if target.suffix == ".html" else "max-age=3600")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        endpoint = urlsplit(self.path).path
        if endpoint not in {"/api/decision", "/api/batch-decision", "/api/pilot-decision"}:
            return self.send_error(404)
        if self.headers.get("X-Cepa-Review") != "1" or "application/json" not in self.headers.get("Content-Type", ""):
            return self.send_json({"error": "Invalid review request"}, 400)
        origin = self.headers.get("Origin", "")
        if origin and origin != "http://127.0.0.1:8765":
            return self.send_json({"error": "Invalid origin"}, 403)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > (100000 if endpoint in {"/api/batch-decision", "/api/pilot-decision"} else 20000):
                raise ValueError("Invalid request size")
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError("Invalid review payload")
            if endpoint in {"/api/batch-decision", "/api/pilot-decision"}:
                saved = update_focused_decisions(payload, pilot=endpoint == "/api/pilot-decision")
                return self.send_json({"saved": saved})
            queue = payload["queue"]
            gid = payload["image_id"]
            class_id = str(payload["class_id"])
            decision = payload["reviewer_decision"]
            reviewer = str(payload.get("reviewer", "")).strip()
            notes = str(payload.get("reviewer_notes", "")).strip()
            corrections = str(payload.get("correction_requirements", "")).strip()
            if queue not in QUEUES or decision not in DECISIONS or not reviewer or any(len(s) > 4000 for s in (reviewer, notes, corrections)):
                raise ValueError("Choose a valid decision and enter a reviewer name")
        except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
            return self.send_json({"error": str(exc)}, 400)
        with LOCK:
            rows = read_rows()
            matches = [r for r in rows if (r["queue"], r["image_id"], r["class_id"]) == (queue, gid, class_id)]
            if len(matches) != 1:
                return self.send_json({"error": "Review item not found"}, 404)
            row = matches[0]
            row.update({"review_status": "Reviewed", "reviewer_decision": decision,
                        "reviewer": reviewer, "reviewer_notes": notes,
                        "correction_requirements": corrections,
                        "reviewed_at": datetime.now(timezone.utc).isoformat()})
            save_rows(rows)
        return self.send_json({"saved": True, "row": row})


def main():
    if not CSV_PATH.is_file():
        raise SystemExit("Run prepare_review_queues.py before opening the dashboard")
    server = ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
    print("CEPA review dashboard: http://127.0.0.1:8765/", flush=True)
    print("Full-queue decisions: queue_reviews.csv; pilot decisions: automated/pilot_review/pilot_reviews.csv. Press Ctrl+C to stop.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
