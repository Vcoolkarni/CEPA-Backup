"""Batch aggregation of the shared per-image contract."""
import argparse
import json
from pathlib import Path
from uuid import uuid4
import config
from onion_pipeline import analyze_image, new_result, failed_result, empty_summary, timestamp


def process_batch(folder, output_file=None, *, save=True, reference_confirmed=False):
    folder = Path(str(folder).strip().strip('"'))
    report = {"schema_version": config.SCHEMA_VERSION, "report_type": "batch",
              "report_id": uuid4().hex, "timestamp": timestamp(), "folder": str(folder),
              "models": config.model_metadata(), "grading_rules": config.grading_rules(),
              "success": False, "status": "error", "message": "", "failure": None,
              "total_images": 0, "successful_images": 0, "failed_images": 0,
              "error_images": 0, "not_assessable_images": 0,
              "total_onions": 0, "total_assessed_onions": 0,
              **empty_summary(), "images": [],
              "detected_defect_totals": {name: 0 for name in config.SUPPORTED_DEFECTS},
              "review_defect_count": 0}

    def finish():
        if save:
            from reporting import save_reports
            save_reports(report, output_file)
        return report

    def fail(status, code, message):
        report.update(status=status, failure={"code": code, "message": message}, message=message)
        return finish()

    try:
        if not folder.is_dir():
            return fail("error", "invalid_folder", "Folder does not exist or is not a directory.")
        images = sorted((p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in config.IMAGE_EXTENSIONS),
                        key=lambda p: p.name.lower())
    except OSError as exc:
        return fail("error", "invalid_folder", f"Cannot read folder: {exc}")
    report["total_images"] = len(images)
    if not images:
        return fail("not_assessable", "empty_batch", "Folder contains no supported image files.")
    for image in images:
        try:
            result = analyze_image(str(image), reference_confirmed=reference_confirmed)
            if result.get("success"):
                summary = result["summary"]  # actual pipeline contract
                count = result["onion_count"]
                if count <= 0 or summary["grade_a_count"]+summary["urs_count"] != count:
                    raise ValueError("Invalid assessment counts.")
                if summary["assessed_onion_count"] != count:
                    raise ValueError("Assessed onion count disagrees with image count.")
                for name in config.SUPPORTED_DEFECTS:
                    if not 0 <= summary["defect_counts"][name] <= count:
                        raise ValueError("Invalid defect counts.")
        except Exception as exc:
            result = failed_result(new_result(image), "error", "image_processing_exception",
                                   f"Image processing failed: {type(exc).__name__}: {exc}")
        report["images"].append(result)
        for defect in result.get("all_defects_detected", []):
            if defect["class"] in config.SUPPORTED_DEFECTS:
                report["detected_defect_totals"][defect["class"]] += 1
        report["review_defect_count"] += len(result.get("review_defects", []))
        if not result["success"]:
            report["failed_images"] += 1
            report["not_assessable_images" if result["status"] == "not_assessable" else "error_images"] += 1
            continue
        report["successful_images"] += 1
        report["total_assessed_onions"] += result["onion_count"]
        for key in ("grade_a_count", "urs_count", "undersized_count", "oversized_count"):
            report[key] += result["summary"][key]
        for name in config.SUPPORTED_DEFECTS:
            report["defect_counts"][name] += result["summary"]["defect_counts"][name]
    count = report["total_assessed_onions"]
    report["total_onions"] = report["assessed_onion_count"] = count
    if count == 0:
        return fail("not_assessable", "all_images_failed", "No images could be assessed. See each image's failure information.")
    for name in ("grade_a", "urs"):
        report[name+"_percentage"] = round(100*report[name+"_count"]/count, 2)
    report.update(success=True, status="partial_success" if report["failed_images"] else "success",
                  message="Batch completed; percentages use assessed onions only.")
    return finish()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="OnionAI local batch assessment")
    parser.add_argument("folder", nargs="?")
    parser.add_argument("--output", help="JSON report path; HTML is saved alongside")
    parser.add_argument("--reference-confirmed", action="store_true", help="Declare that every image used the actual 50 x 50 mm capture reference")
    args = parser.parse_args()
    report = process_batch(args.folder or input("Enter image folder path: "), args.output,
                           reference_confirmed=args.reference_confirmed)
    print(json.dumps(report, indent=2, allow_nan=False))
