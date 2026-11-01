"""Long-running CEPA job worker backed by the existing OnionAI pipeline."""
from __future__ import annotations

import logging
import os
import signal
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping

import httpx


DEFAULT_BACKEND_URL = ""
DEFAULT_WORKER_ID = "onionai-rtx4050"
EMPTY_QUEUE_DELAY_SECONDS = 3.0
INITIAL_RETRY_DELAY_SECONDS = 5.0
MAX_RETRY_DELAY_SECONDS = 60.0
HTTP_TIMEOUT = httpx.Timeout(connect=10.0, read=120.0, write=30.0, pool=10.0)

LOGGER = logging.getLogger("onion_worker")


class ConfigurationError(ValueError):
    """Raised when required worker configuration is absent or invalid."""


class BackendProtocolError(RuntimeError):
    """Raised when the backend returns an unexpected response shape."""


@dataclass(frozen=True)
class WorkerConfig:
    backend_url: str
    worker_token: str
    worker_id: str

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> "WorkerConfig":
        values = os.environ if environ is None else environ
        backend_url = values.get("ONIONAI_BACKEND_URL", DEFAULT_BACKEND_URL).strip().rstrip("/")
        worker_token = values.get("ONIONAI_WORKER_TOKEN", "").strip()
        worker_id = values.get("ONIONAI_WORKER_ID", DEFAULT_WORKER_ID).strip()

        if not worker_token:
            raise ConfigurationError("ONIONAI_WORKER_TOKEN is required")
        if not backend_url:
            raise ConfigurationError("ONIONAI_BACKEND_URL is required")
        if not worker_id:
            raise ConfigurationError("ONIONAI_WORKER_ID must not be empty")

        try:
            parsed_url = httpx.URL(backend_url)
        except Exception as exc:
            raise ConfigurationError("ONIONAI_BACKEND_URL is invalid") from exc
        if parsed_url.scheme not in ("http", "https") or not parsed_url.host:
            raise ConfigurationError("ONIONAI_BACKEND_URL must be an HTTP(S) URL")

        return cls(backend_url=backend_url, worker_token=worker_token, worker_id=worker_id)


class OnionWorker:
    def __init__(
        self,
        config: WorkerConfig,
        analyze_image: Callable[..., dict[str, Any]],
        *,
        client: httpx.Client | None = None,
        logger: logging.Logger = LOGGER,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.config = config
        self.analyze_image = analyze_image
        self.logger = logger
        self.sleep = sleep
        self._owns_client = client is None
        self.client = client or httpx.Client(
            base_url=config.backend_url,
            timeout=HTTP_TIMEOUT,
        )

    @property
    def authorization_headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.config.worker_token}"}

    def close(self) -> None:
        if self._owns_client:
            self.client.close()

    def _safe_error(self, exc: BaseException) -> str:
        message = f"{type(exc).__name__}: {exc}"
        if self.config.worker_token:
            message = message.replace(self.config.worker_token, "[REDACTED]")
        return message[:1000]

    def poll_next_job(self) -> dict[str, Any] | None:
        headers = {
            **self.authorization_headers,
            "X-Worker-ID": self.config.worker_id,
        }
        response = self.client.get("/api/ml/jobs/next", headers=headers)
        response.raise_for_status()
        try:
            payload = response.json()
        except ValueError as exc:
            raise BackendProtocolError("Backend returned malformed JSON") from exc

        if not isinstance(payload, dict):
            raise BackendProtocolError("Job response must be a JSON object")
        if payload.get("job") is None and "job" in payload:
            return None
        if not payload:
            return None

        required = ("job_id", "batch_id", "attempts")
        if any(not payload.get(field) for field in required[:2]) or "attempts" not in payload:
            raise BackendProtocolError("Job response is missing required fields")
        return payload

    def download_image(self, job_id: str) -> Path:
        response = self.client.get(
            f"/api/ml/jobs/{job_id}/image",
            headers=self.authorization_headers,
        )
        response.raise_for_status()
        if not response.content:
            raise BackendProtocolError("Downloaded job image is empty")

        suffix = {
            "image/jpeg": ".jpg",
            "image/png": ".png",
            "image/webp": ".webp",
        }.get(response.headers.get("content-type", "").split(";", 1)[0].lower(), ".img")
        temporary = tempfile.NamedTemporaryFile(prefix="cepa-onion-", suffix=suffix, delete=False)
        path = Path(temporary.name)
        try:
            with temporary:
                temporary.write(response.content)
        except Exception:
            path.unlink(missing_ok=True)
            raise
        return path

    def submit_result(self, job_id: str, batch_id: str, result: dict[str, Any]) -> None:
        response = self.client.post(
            f"/api/ml/jobs/{job_id}/result",
            headers={
                **self.authorization_headers,
                "X-Worker-ID": self.config.worker_id,
            },
            json={"batch_id": batch_id, "result": result},
        )
        response.raise_for_status()

    def report_failure(self, job_id: str, error: str) -> None:
        response = self.client.post(
            f"/api/ml/jobs/{job_id}/fail",
            headers=self.authorization_headers,
            json={"worker_id": self.config.worker_id, "error": error},
        )
        response.raise_for_status()

    def process_job(self, job: dict[str, Any]) -> None:
        job_id = str(job["job_id"])
        batch_id = str(job["batch_id"])
        attempts = job.get("attempts")
        temporary_image: Path | None = None
        self.logger.info("Processing job_id=%s batch_id=%s attempt=%s", job_id, batch_id, attempts)

        try:
            temporary_image = self.download_image(job_id)
            result = self.analyze_image(temporary_image, reference_confirmed=True)
            if not isinstance(result, dict):
                raise TypeError("analyze_image must return a dictionary")
        except Exception as exc:
            safe_error = self._safe_error(exc)
            self.logger.error("Job failed job_id=%s batch_id=%s: %s", job_id, batch_id, safe_error)
            try:
                self.report_failure(job_id, safe_error)
            except Exception as report_exc:
                self.logger.error(
                    "Could not report failure job_id=%s batch_id=%s: %s",
                    job_id,
                    batch_id,
                    self._safe_error(report_exc),
                )
            if temporary_image is not None:
                temporary_image.unlink(missing_ok=True)
            return

        try:
            self.submit_result(job_id, batch_id, result)
            self.logger.info("Completed job_id=%s batch_id=%s", job_id, batch_id)
        except Exception as exc:
            self.logger.error(
                "Result submission failed job_id=%s batch_id=%s: %s",
                job_id,
                batch_id,
                self._safe_error(exc),
            )
        finally:
            if temporary_image is not None:
                temporary_image.unlink(missing_ok=True)

    def poll_once(self) -> str:
        try:
            job = self.poll_next_job()
        except Exception as exc:
            self.logger.warning("Backend polling failed: %s", self._safe_error(exc))
            return "backend_error"

        if job is None:
            return "empty"

        self.process_job(job)
        return "processed"

    def run(
        self,
        stop_event: threading.Event,
        *,
        max_iterations: int | None = None,
    ) -> None:
        retry_delay = INITIAL_RETRY_DELAY_SECONDS
        iterations = 0
        while not stop_event.is_set():
            if max_iterations is not None and iterations >= max_iterations:
                break
            iterations += 1
            outcome = self.poll_once()

            if outcome == "backend_error":
                if stop_event.wait(retry_delay):
                    break
                retry_delay = min(retry_delay * 2, MAX_RETRY_DELAY_SECONDS)
            elif outcome == "empty":
                retry_delay = INITIAL_RETRY_DELAY_SECONDS
                if stop_event.wait(EMPTY_QUEUE_DELAY_SECONDS):
                    break
            else:
                retry_delay = INITIAL_RETRY_DELAY_SECONDS


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        config = WorkerConfig.from_env()
    except ConfigurationError as exc:
        LOGGER.error("Worker configuration error: %s", exc)
        return 2

    LOGGER.info("Starting OnionAI worker backend=%s worker_id=%s", config.backend_url, config.worker_id)
    LOGGER.info("Worker token configured")

    # Importing lazily keeps configuration checks and unit tests independent of model loading.
    from onion_pipeline import analyze_image

    stop_event = threading.Event()

    def request_shutdown(signum: int, _frame: object) -> None:
        LOGGER.info("Shutdown requested signal=%s", signum)
        stop_event.set()

    signal.signal(signal.SIGINT, request_shutdown)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, request_shutdown)

    worker = OnionWorker(config, analyze_image)
    try:
        worker.run(stop_event)
    finally:
        worker.close()
    LOGGER.info("OnionAI worker stopped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
