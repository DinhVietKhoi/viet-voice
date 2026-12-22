from __future__ import annotations

import json
import logging
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)
STORAGE_DIRECTORY = Path(__file__).resolve().parent.parent / "local-data" / "narrations"
executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="narration")
registry_lock = threading.RLock()
jobs: dict[str, dict] = {}
cancel_events: dict[str, threading.Event] = {}


class NarrationCancelled(Exception):
    pass


def persist_job(job: dict) -> None:
    directory = STORAGE_DIRECTORY / job["id"]
    directory.mkdir(parents=True, exist_ok=True)
    temporary_path = directory / "job.json.tmp"
    temporary_path.write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary_path.replace(directory / "job.json")


def load_history() -> None:
    if not STORAGE_DIRECTORY.exists():
        return
    for metadata_path in STORAGE_DIRECTORY.glob("*/job.json"):
        try:
            job = json.loads(metadata_path.read_text(encoding="utf-8"))
            if job["id"] != metadata_path.parent.name:
                continue
            if job["state"] in ("queued", "running"):
                job.update(state="interrupted", message="Ứng dụng đã dừng trước khi tạo xong. Hãy tạo lại bài này.")
                persist_job(job)
            jobs[job["id"]] = job
        except (OSError, ValueError, KeyError):
            logger.exception("Cannot restore narration metadata")


def list_jobs() -> list[dict]:
    with registry_lock:
        return [dict(job) for job in sorted(jobs.values(), key=lambda job: job["created_at"], reverse=True)[:100]]


def get_job(job_id: str) -> dict:
    with registry_lock:
        if job_id not in jobs:
            raise KeyError(job_id)
        return dict(jobs[job_id])


def create_job(text: str, voice_id: str, speed: float, paragraph_pause: float, seed: int, synthesize, *,
               punctuation_pauses: dict | None = None, pronunciation_dictionary: dict | None = None,
               delivery_style: str = "tu_nhien") -> dict:
    with registry_lock:
        if sum(job["state"] in ("queued", "running") for job in jobs.values()) >= 3:
            raise ValueError("Đã có 3 bài đang chờ hoặc đang tạo. Hãy đợi một bài hoàn tất.")
        job_id = uuid.uuid4().hex
        job = {
            "id": job_id, "title": " ".join(text.split())[:72], "text": text,
            "voice_id": voice_id, "speed": speed, "paragraph_pause": paragraph_pause, "seed": seed,
            "punctuation_pauses": dict(punctuation_pauses) if punctuation_pauses is not None else None,
            "pronunciation_dictionary": dict(pronunciation_dictionary or {}),
            "delivery_style": delivery_style,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "state": "queued", "message": "Đang chờ đến lượt.",
            "completed_chunks": 0, "total_chunks": 0, "duration_seconds": None,
            "generation_seconds": None, "audio_url": None, "training_performed": False,
        }
        jobs[job_id] = job
        cancel_events[job_id] = threading.Event()
        persist_job(job)
        executor.submit(run_job, job_id, synthesize)
        return dict(job)


def run_job(job_id: str, synthesize) -> None:
    started_at = time.monotonic()
    cancellation = cancel_events[job_id]

    def report_progress(completed_chunks: int, total_chunks: int) -> None:
        if cancellation.is_set():
            raise NarrationCancelled()
        with registry_lock:
            job = jobs[job_id]
            job.update(completed_chunks=completed_chunks, total_chunks=total_chunks,
                       message=f"Đã tạo {completed_chunks}/{total_chunks} đoạn.")
            persist_job(job)

    try:
        with registry_lock:
            job = jobs[job_id]
            if cancellation.is_set():
                raise NarrationCancelled()
            job.update(state="running", message="Đang nạp bộ máy giọng nói; lần đầu có thể cần tải trọng số.")
            persist_job(job)
        audio_bytes = synthesize(
            job["text"], job["voice_id"], job["seed"], progress_callback=report_progress,
            speed=job["speed"], paragraph_pause=job["paragraph_pause"],
            punctuation_pauses=job.get("punctuation_pauses"),
            pronunciation_dictionary=job.get("pronunciation_dictionary", {}),
            delivery_style=job.get("delivery_style", "tu_nhien"),
        )
        if cancellation.is_set():
            raise NarrationCancelled()
        import io
        import soundfile as sf

        audio_information = sf.info(io.BytesIO(audio_bytes))
        directory = STORAGE_DIRECTORY / job_id
        (directory / "result.wav").write_bytes(audio_bytes)
        (directory / "text.txt").write_text(job["text"], encoding="utf-8")
        with registry_lock:
            job.update(state="completed", message="Đã tạo và lưu trên máy.",
                       duration_seconds=audio_information.duration,
                       generation_seconds=round(time.monotonic() - started_at, 2),
                       audio_url=f"/api/narrations/{job_id}/audio")
            persist_job(job)
    except NarrationCancelled:
        with registry_lock:
            jobs[job_id].update(state="cancelled", message="Đã dừng tạo bài. Bản audio chưa hoàn tất không được xuất.")
            persist_job(jobs[job_id])
    except Exception:
        logger.exception("Narration job %s failed", job_id)
        with registry_lock:
            jobs[job_id].update(state="failed", message="Không tạo được bài. Xem log máy chủ, kiểm tra bộ máy hoặc dung lượng rồi thử lại.")
            persist_job(jobs[job_id])
    finally:
        with registry_lock:
            cancel_events.pop(job_id, None)


def cancel_job(job_id: str) -> dict:
    with registry_lock:
        job = jobs[job_id]
        if job["state"] in ("queued", "running"):
            cancellation = cancel_events.get(job_id)
            if cancellation is not None:
                cancellation.set()
                job["message"] = "Đang dừng sau đoạn đang xử lý…"
                persist_job(job)
        return dict(job)


def close_jobs() -> None:
    with registry_lock:
        for cancellation in cancel_events.values():
            cancellation.set()
    executor.shutdown(wait=True, cancel_futures=False)
