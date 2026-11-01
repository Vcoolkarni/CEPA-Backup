import io
import logging
import os
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import httpx

import onion_worker as worker_module


TOKEN = "unit-test-worker-secret"
JOB = {"job_id": "job-1", "batch_id": "batch-1", "image_path": "/storage/images/a.jpg", "attempts": 1}


def config(**overrides):
    values = {
        "backend_url": "http://backend.test",
        "worker_token": TOKEN,
        "worker_id": "worker-a",
    }
    values.update(overrides)
    return worker_module.WorkerConfig(**values)


def response(status=200, *, json=None, content=None, headers=None, request=None):
    request = request or httpx.Request("GET", "http://backend.test/test")
    if json is not None:
        return httpx.Response(status, json=json, headers=headers, request=request)
    return httpx.Response(status, content=content or b"", headers=headers, request=request)


class OnionWorkerTests(unittest.TestCase):
    def make_worker(self, handler, analyze=None, logger=None):
        client = httpx.Client(base_url="http://backend.test", transport=httpx.MockTransport(handler))
        self.addCleanup(client.close)
        return worker_module.OnionWorker(
            config(),
            analyze or Mock(return_value={"success": True}),
            client=client,
            logger=logger or logging.getLogger("test_onion_worker"),
        )

    def test_missing_token_configuration_is_rejected_without_printing_token(self):
        stream = io.StringIO()
        with patch.dict(os.environ, {}, clear=True), patch("sys.stderr", stream), patch("sys.stdout", stream):
            with self.assertRaises(worker_module.ConfigurationError):
                worker_module.WorkerConfig.from_env()
        self.assertNotIn(TOKEN, stream.getvalue())

    def test_configuration_values_and_defaults(self):
        configured = worker_module.WorkerConfig.from_env({
            "ONIONAI_WORKER_TOKEN": TOKEN,
            "ONIONAI_BACKEND_URL": "http://custom.test/",
            "ONIONAI_WORKER_ID": "custom-worker",
        })
        self.assertEqual(configured.backend_url, "http://custom.test")
        self.assertEqual(configured.worker_id, "custom-worker")

        with self.assertRaisesRegex(worker_module.ConfigurationError, "ONIONAI_BACKEND_URL is required"):
            worker_module.WorkerConfig.from_env({"ONIONAI_WORKER_TOKEN": TOKEN})

        default_id = worker_module.WorkerConfig.from_env({
            "ONIONAI_WORKER_TOKEN": TOKEN,
            "ONIONAI_BACKEND_URL": "https://backend.test",
        })
        self.assertEqual(default_id.worker_id, worker_module.DEFAULT_WORKER_ID)

    def test_successful_job_polling_sends_required_headers(self):
        seen = {}
        def handler(request):
            seen["request"] = request
            return response(json=JOB, request=request)
        worker = self.make_worker(handler)
        self.assertEqual(worker.poll_next_job(), JOB)
        self.assertEqual(seen["request"].url.path, "/api/ml/jobs/next")
        self.assertEqual(seen["request"].headers["authorization"], f"Bearer {TOKEN}")
        self.assertEqual(seen["request"].headers["x-worker-id"], "worker-a")

    def test_no_job_response_waits_without_crashing(self):
        worker = self.make_worker(lambda request: response(json={"job": None}, request=request))
        stop = Mock(wraps=threading.Event())
        worker.run(stop, max_iterations=1)
        stop.wait.assert_called_once_with(worker_module.EMPTY_QUEUE_DELAY_SECONDS)

    def test_image_download_uses_authentication_and_saves_file(self):
        seen = {}
        def handler(request):
            seen["request"] = request
            return response(content=b"image", headers={"content-type": "image/jpeg"}, request=request)
        worker = self.make_worker(handler)
        path = worker.download_image("job-1")
        self.addCleanup(path.unlink, missing_ok=True)
        self.assertEqual(path.read_bytes(), b"image")
        self.assertEqual(seen["request"].url.path, "/api/ml/jobs/job-1/image")
        self.assertEqual(seen["request"].headers["authorization"], f"Bearer {TOKEN}")

    def test_successful_inference_and_submission_preserve_raw_result(self):
        raw_result = {"report_id": "original", "nested": {"count": 2}}
        original = {"report_id": "original", "nested": {"count": 2}}
        analyze = Mock(return_value=raw_result)
        seen = []
        def handler(request):
            seen.append(request)
            if request.method == "GET":
                return response(content=b"image", request=request)
            return response(json={"status": "completed"}, request=request)
        worker = self.make_worker(handler, analyze=analyze)
        worker.process_job(JOB)
        analyze.assert_called_once()
        self.assertTrue(analyze.call_args.kwargs["reference_confirmed"])
        self.assertFalse(Path(analyze.call_args.args[0]).exists())
        self.assertEqual(raw_result, original)
        submitted = __import__("json").loads(seen[1].content)
        self.assertEqual(submitted, {"batch_id": "batch-1", "result": original})
        self.assertEqual(seen[1].headers["x-worker-id"], "worker-a")
        self.assertNotIn("batch_id", raw_result)

    def test_inference_failure_reports_fail_and_cleans_up(self):
        analyze = Mock(side_effect=RuntimeError("inference failed"))
        seen = []
        def handler(request):
            seen.append(request)
            if request.method == "GET":
                return response(content=b"image", request=request)
            return response(json={"status": "pending"}, request=request)
        worker = self.make_worker(handler, analyze=analyze)
        worker.process_job(JOB)
        temp_path = Path(analyze.call_args.args[0])
        self.assertFalse(temp_path.exists())
        self.assertEqual(seen[1].url.path, "/api/ml/jobs/job-1/fail")
        self.assertEqual(__import__("json").loads(seen[1].content)["worker_id"], "worker-a")

    def test_backend_http_failure_is_handled(self):
        worker = self.make_worker(lambda request: response(status=503, request=request))
        self.assertEqual(worker.poll_once(), "backend_error")

    def test_download_failure_reports_fail_without_temp_file(self):
        requests = []
        def handler(request):
            requests.append(request)
            return response(status=500 if request.method == "GET" else 200, json={} if request.method == "POST" else None, request=request)
        worker = self.make_worker(handler)
        worker.process_job(JOB)
        self.assertEqual(requests[-1].url.path, "/api/ml/jobs/job-1/fail")

    def test_token_and_authorization_header_are_never_logged(self):
        stream = io.StringIO()
        logger = logging.getLogger("test_onion_worker.security")
        logger.handlers = [logging.StreamHandler(stream)]
        logger.setLevel(logging.DEBUG)
        logger.propagate = False
        worker = self.make_worker(
            lambda request: (_ for _ in ()).throw(httpx.ConnectError(f"failed {TOKEN}", request=request)),
            logger=logger,
        )
        worker.poll_once()
        output = stream.getvalue()
        self.assertNotIn(TOKEN, output)
        self.assertNotIn("Authorization", output)
        self.assertIn("[REDACTED]", output)

    def test_graceful_shutdown_exits_without_polling(self):
        called = Mock()
        worker = self.make_worker(lambda request: called(request))
        stop = threading.Event()
        stop.set()
        worker.run(stop)
        called.assert_not_called()

    def test_malformed_backend_responses_are_handled(self):
        malformed = self.make_worker(lambda request: response(content=b"not-json", request=request))
        self.assertEqual(malformed.poll_once(), "backend_error")

        missing = self.make_worker(lambda request: response(json={"job_id": "job-1"}, request=request))
        self.assertEqual(missing.poll_once(), "backend_error")

    def test_result_submission_failure_does_not_crash_or_report_fail(self):
        requests = []
        def handler(request):
            requests.append(request)
            if request.method == "GET":
                return response(content=b"image", request=request)
            return response(status=500, request=request)
        worker = self.make_worker(handler)
        worker.process_job(JOB)
        self.assertEqual(len(requests), 2)
        self.assertEqual(requests[-1].url.path, "/api/ml/jobs/job-1/result")


if __name__ == "__main__":
    unittest.main()
