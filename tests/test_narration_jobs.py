import io
import json
import runpy
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import numpy as np
import soundfile as sf

from backend import narration_jobs


class NarrationJobTests(unittest.TestCase):
    def test_import_does_not_modify_existing_library(self):
        with tempfile.TemporaryDirectory() as isolated_repository:
            repository_directory = Path(isolated_repository)
            backend_directory = repository_directory / "backend"
            backend_directory.mkdir()
            module_path = backend_directory / "narration_jobs.py"
            module_path.write_text(Path(narration_jobs.__file__).read_text(encoding="utf-8"), encoding="utf-8")
            metadata_directory = repository_directory / "local-data" / "narrations" / "active"
            metadata_directory.mkdir(parents=True)
            metadata_path = metadata_directory / "job.json"
            original_metadata = json.dumps({"id": "active", "state": "running"})
            metadata_path.write_text(original_metadata, encoding="utf-8")
            imported_module = runpy.run_path(str(module_path))
            try:
                self.assertEqual(metadata_path.read_text(encoding="utf-8"), original_metadata)
            finally:
                imported_module["close_jobs"]()

    def setUp(self):
        self.storage = tempfile.TemporaryDirectory()
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.patches = [
            patch.object(narration_jobs, "STORAGE_DIRECTORY", Path(self.storage.name)),
            patch.object(narration_jobs, "jobs", {}),
            patch.object(narration_jobs, "cancel_events", {}),
            patch.object(narration_jobs, "executor", self.executor),
        ]
        for replacement in self.patches:
            replacement.start()
        self.addCleanup(self.clean_up)

    def clean_up(self):
        narration_jobs.close_jobs()
        for replacement in reversed(self.patches):
            replacement.stop()
        self.storage.cleanup()

    def test_completed_audio_and_text_survive_history_reload(self):
        def synthesize_fixture(text, voice_id, seed, **options):
            options["progress_callback"](1, 1)
            audio_buffer = io.BytesIO()
            sf.write(audio_buffer, np.zeros(800, dtype=np.float32), 8000, format="WAV")
            return audio_buffer.getvalue()

        created_job = narration_jobs.create_job("Nội dung kiểm thử", "huu_dat", 0.94, 0.8, 42, synthesize_fixture)
        self.executor.shutdown(wait=True)
        completed_job = narration_jobs.get_job(created_job["id"])
        self.assertEqual(completed_job["state"], "completed")
        self.assertFalse(completed_job["training_performed"])
        self.assertAlmostEqual(completed_job["duration_seconds"], 0.1)
        job_directory = Path(self.storage.name) / created_job["id"]
        self.assertEqual((job_directory / "text.txt").read_text(encoding="utf-8"), "Nội dung kiểm thử")
        self.assertTrue((job_directory / "result.wav").is_file())
        narration_jobs.jobs.clear()
        narration_jobs.load_history()
        self.assertEqual(narration_jobs.get_job(created_job["id"])["state"], "completed")

    def test_capacity_and_cancellation_do_not_export_partial_audio(self):
        worker_started = threading.Event()
        finish_chunk = threading.Event()

        def synthesize_fixture(text, voice_id, seed, **options):
            worker_started.set()
            if not finish_chunk.wait(timeout=5):
                raise RuntimeError("Test fixture timed out")
            options["progress_callback"](1, 2)
            raise AssertionError("Cancelled job continued past callback")

        first_job = narration_jobs.create_job("Một", "huu_dat", 0.94, 0.8, 42, synthesize_fixture)
        self.assertTrue(worker_started.wait(timeout=5))
        queued_jobs = [narration_jobs.create_job(text, "huu_dat", 0.94, 0.8, 42, synthesize_fixture) for text in ("Hai", "Ba")]
        try:
            with self.assertRaises(ValueError):
                narration_jobs.create_job("Bốn", "huu_dat", 0.94, 0.8, 42, synthesize_fixture)
            for job in [first_job, *queued_jobs]:
                narration_jobs.cancel_job(job["id"])
        finally:
            finish_chunk.set()
        self.executor.shutdown(wait=True)
        for job in narration_jobs.list_jobs():
            self.assertEqual(job["state"], "cancelled")
            self.assertIsNone(job["audio_url"])
            self.assertFalse((Path(self.storage.name) / job["id"] / "result.wav").exists())

    def test_reload_marks_unfinished_jobs_interrupted(self):
        job_directory = Path(self.storage.name) / "unfinished"
        job_directory.mkdir()
        (job_directory / "job.json").write_text(json.dumps({"id": "unfinished", "state": "running"}), encoding="utf-8")
        narration_jobs.load_history()
        self.assertEqual(narration_jobs.get_job("unfinished")["state"], "interrupted")
        saved_metadata = json.loads((job_directory / "job.json").read_text(encoding="utf-8"))
        self.assertEqual(saved_metadata["state"], "interrupted")


if __name__ == "__main__":
    unittest.main()
