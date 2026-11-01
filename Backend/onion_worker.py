import os
import tempfile
import time
from pathlib import Path

import requests

from onion_pipeline import analyze_image


BACKEND_URL = os.getenv("CEPA_BACKEND_URL", "")
WORKER_TOKEN = os.getenv("ONIONAI_WORKER_TOKEN", "")
WORKER_ID = os.getenv("ONIONAI_WORKER_ID", "onionai-local-01")

POLL_SECONDS = 2


def headers():
    return {
        "Authorization": f"Bearer {WORKER_TOKEN}",
        "X-Worker-ID": WORKER_ID,
    }


def parse_claim_response(payload):
    if not isinstance(payload, dict):
        raise RuntimeError("Backend returned a non-object job response")
    if "job" in payload:
        if payload["job"] is None:
            return None
        raise RuntimeError("Backend returned an invalid empty-queue response")
    required_fields = ("job_id", "batch_id", "attempts")
    if any(field not in payload for field in required_fields):
        raise RuntimeError("Backend returned an invalid claimed-job payload")
    return payload


def claim_job():
    response = requests.get(
        f"{BACKEND_URL}/api/ml/jobs/next",
        headers=headers(),
        timeout=30,
    )
    response.raise_for_status()
    return parse_claim_response(response.json())


def download_image(job_id: str, destination: Path):
    response = requests.get(
        f"{BACKEND_URL}/api/ml/jobs/{job_id}/image",
        headers=headers(),
        timeout=60,
    )
    response.raise_for_status()
    destination.write_bytes(response.content)


def submit_result(job_id: str, batch_id: str, result: dict):
    response = requests.post(
        f"{BACKEND_URL}/api/ml/jobs/{job_id}/result",
        headers=headers(),
        json={
            "batch_id": batch_id,
            "result": result,
        },
        timeout=60,
    )
    response.raise_for_status()


def submit_failure(job_id: str, error: str):
    response = requests.post(
        f"{BACKEND_URL}/api/ml/jobs/{job_id}/fail",
        headers=headers(),
        json={
            "worker_id": WORKER_ID,
            "error": error[:2000],
        },
        timeout=60,
    )
    response.raise_for_status()


def process_job(job):
    job_id = job["job_id"]
    batch_id = job["batch_id"]
    started_at = time.monotonic()

    with tempfile.TemporaryDirectory(prefix="cepa_worker_") as temp_dir:
        image_path = Path(temp_dir) / "input.jpg"

        print(f"[worker] downloading image job={job_id}", flush=True)
        download_started_at = time.monotonic()
        download_image(job_id, image_path)
        print(
            f"[worker] image downloaded job={job_id} "
            f"bytes={image_path.stat().st_size} "
            f"seconds={time.monotonic() - download_started_at:.2f}",
            flush=True,
        )

        print(f"[worker] starting OnionAI inference job={job_id}", flush=True)
        inference_started_at = time.monotonic()
        result = analyze_image(
            image_path,
            reference_confirmed=False,
        )
        print(
            f"[worker] inference completed job={job_id} "
            f"status={result.get('status')} "
            f"seconds={time.monotonic() - inference_started_at:.2f}",
            flush=True,
        )

        print(f"[worker] submitting result job={job_id}", flush=True)
        submit_started_at = time.monotonic()
        submit_result(job_id, batch_id, result)

        print(
            f"[worker] completed job={job_id} batch={batch_id} "
            f"status={result.get('status')} "
            f"submit_seconds={time.monotonic() - submit_started_at:.2f} "
            f"total_seconds={time.monotonic() - started_at:.2f}",
            flush=True,
        )


def main():
    if not BACKEND_URL:
        raise RuntimeError("CEPA_BACKEND_URL is not set")
    if not WORKER_TOKEN:
        raise RuntimeError("ONIONAI_WORKER_TOKEN is not set")

    print(
        f"[worker] backend={BACKEND_URL} worker_id={WORKER_ID}",
        flush=True,
    )

    while True:
        try:
            job = claim_job()

            if job is None:
                time.sleep(POLL_SECONDS)
                continue

            print(
                f"[worker] claimed job={job['job_id']} "
                f"batch={job['batch_id']}",
                flush=True,
            )

            try:
                process_job(job)
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
                print(f"[worker] failed: {error}", flush=True)

                try:
                    submit_failure(job["job_id"], error)
                except Exception as fail_exc:
                    print(
                        f"[worker] could not report failure: "
                        f"{type(fail_exc).__name__}: {fail_exc}",
                        flush=True,
                    )

        except requests.RequestException as exc:
            print(f"[worker] backend request error: {exc}", flush=True)
            time.sleep(5)
        except Exception as exc:
            print(f"[worker] unexpected error: {type(exc).__name__}: {exc}", flush=True)
            time.sleep(5)


if __name__ == "__main__":
    main()


