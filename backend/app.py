"""Local API for VoxCPM2. Model loading is lazy and inference is serialized."""
from __future__ import annotations

import io
import json
import logging
import os
import re
import tempfile
import threading
import subprocess
import sys
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend import narration_jobs

logger = logging.getLogger(__name__)


@asynccontextmanager
async def app_lifespan(application: FastAPI):
    narration_jobs.load_history()
    try:
        yield
    finally:
        from starlette.concurrency import run_in_threadpool

        await run_in_threadpool(narration_jobs.close_jobs)


app = FastAPI(title="Viet Voice", docs_url="/api/docs", lifespan=app_lifespan)
ROOT = Path(__file__).resolve().parent.parent
NARRATION_PRESET = json.loads((ROOT / "config" / "narration.json").read_text(encoding="utf-8"))
MODEL_ID = os.getenv("VIET_VOICE_MODEL", "openbmb/VoxCPM2")
MAX_TEXT = 5000
MAX_UPLOAD = 20 * 1024 * 1024
model = None
korva_model = None
KORVA_VOICES = {"bao_kim", "khanh_vy", "ngoc_huyen", "phuong_linh", "quynh_nhu",
                "gia_bao", "hoang_nam", "huu_dat", "quang_huy", "thanh_phong"}
model_lock = threading.Lock()


class NarrationRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20000)
    voice_id: str = NARRATION_PRESET["voice_id"]
    speed: float = Field(default=NARRATION_PRESET["speed"], ge=0.7, le=1.3, allow_inf_nan=False)
    paragraph_pause: float = Field(default=0.8, ge=0.2, le=2, allow_inf_nan=False)
    seed: int = Field(default=42, ge=0, le=2**32 - 1)


class DatasetPreparationRequest(BaseModel):
    manifest_path: str = Field(min_length=1, max_length=2048)
    consent_record_path: str = Field(min_length=1, max_length=2048)
    rights_confirmed: bool


@app.post("/api/training/prepare")
def prepare_training_dataset(request: DatasetPreparationRequest):
    if not request.rights_confirmed:
        raise HTTPException(400, "Cần xác nhận quyền dùng audio và bản chép trước khi chuẩn bị dữ liệu.")
    manifest_path = Path(request.manifest_path).expanduser()
    consent_path = Path(request.consent_record_path).expanduser()
    if not manifest_path.is_file() or manifest_path.suffix.lower() != ".jsonl":
        raise HTTPException(400, "Cần đường dẫn tới tệp manifest JSONL có thật trên máy.")
    if manifest_path.stat().st_size > 5 * 1024 * 1024:
        raise HTTPException(400, "Manifest vượt 5 MB. Hãy chia thành bộ dữ liệu nhỏ hơn.")
    if not consent_path.is_file() or consent_path.stat().st_size == 0:
        raise HTTPException(400, "Cần tệp ghi nhận quyền sử dụng có nội dung, được lưu trên máy.")
    if consent_path.stat().st_size > 20 * 1024 * 1024:
        raise HTTPException(400, "Tệp ghi nhận quyền sử dụng phải nhỏ hơn 20 MB.")
    prepared_directory = ROOT / "local-data" / "prepared" / uuid.uuid4().hex
    try:
        preparation_result = subprocess.run(
            [sys.executable, str(ROOT / "training/prepare.py"), "--input", str(manifest_path.resolve()),
             "--out", str(prepared_directory)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
            env={**os.environ, "PYTHONUTF8": "1"}, check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(408, "Kiểm tra dữ liệu quá 120 giây. Hãy dùng bộ nhỏ hơn hoặc chạy script chuẩn bị ở terminal.") from exc
    if preparation_result.returncode:
        raise HTTPException(400, preparation_result.stderr.strip()[-1500:] or preparation_result.stdout.strip()[-1500:])
    import hashlib

    consent_record = {"path": str(consent_path.resolve()),
                      "sha256": hashlib.sha256(consent_path.read_bytes()).hexdigest(),
                      "user_attested_rights": True, "independently_verified": False}
    (prepared_directory / "consent-record.local.json").write_text(json.dumps(consent_record, indent=2), encoding="utf-8")
    return {"summary": json.loads((prepared_directory / "summary.json").read_text(encoding="utf-8")),
            "prepared_directory": str(prepared_directory), "training_started": False,
            "message": "Đã kiểm tra định dạng và tách train/validation theo buổi thu. Đây chưa phải xác minh pháp lý hoặc lượt training."}


@app.post("/api/narrations", status_code=202)
def create_narration(request: NarrationRequest):
    import importlib.util

    narration_text = request.text.strip()
    if not narration_text:
        raise HTTPException(400, "Hãy nhập nội dung cần đọc.")
    if request.voice_id not in KORVA_VOICES:
        raise HTTPException(400, "Giọng Korva không hợp lệ.")
    if importlib.util.find_spec("korvatts") is None:
        raise HTTPException(503, "Chưa cài KorvaTTS. Chạy script cài đặt trước khi tạo giọng.")
    try:
        return narration_jobs.create_job(
            narration_text, request.voice_id, request.speed, request.paragraph_pause, request.seed, synthesize_korva,
        )
    except ValueError as exc:
        raise HTTPException(429, str(exc)) from exc


@app.get("/api/narrations")
def list_narrations():
    return narration_jobs.list_jobs()


@app.get("/api/narrations/{job_id}")
def get_narration(job_id: str):
    try:
        return narration_jobs.get_job(job_id)
    except KeyError as exc:
        raise HTTPException(404, "Không tìm thấy bài đọc.") from exc


@app.post("/api/narrations/{job_id}/cancel")
def cancel_narration(job_id: str):
    try:
        return narration_jobs.cancel_job(job_id)
    except KeyError as exc:
        raise HTTPException(404, "Không tìm thấy bài đọc.") from exc


@app.get("/api/narrations/{job_id}/audio")
def narration_audio(job_id: str):
    job = get_narration(job_id)
    if job["state"] != "completed":
        raise HTTPException(409, "Bài đọc chưa hoàn tất.")
    audio_path = narration_jobs.STORAGE_DIRECTORY / job_id / "result.wav"
    if not audio_path.is_file():
        raise HTTPException(404, "Tệp audio không còn trên máy. Hãy tạo lại bài đọc.")
    return FileResponse(audio_path, media_type="audio/wav", filename=f"viet-voice-{job_id[:8]}.wav")


@app.get("/api/narrations/{job_id}/text")
def narration_text(job_id: str):
    job = get_narration(job_id)
    return Response(job["text"], media_type="text/plain; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="viet-voice-{job_id[:8]}.txt"'})


def split_text(text: str, limit: int = 220) -> list[str]:
    """Split at sentences where possible, then words, without dropping text."""
    sentences = re.split(r"(?<=[.!?…])\s+|\n+", text.strip())
    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        words = sentence.split()
        for word in words:
            # Preserve long tokens rather than silently dropping them.
            if current and len(current) + len(word) + 1 > limit:
                chunks.append(current)
                current = ""
            current = f"{current} {word}".strip()
    if current:
        chunks.append(current)
    return chunks


def get_model():
    global model
    if model is None:
        from voxcpm import VoxCPM
        model = VoxCPM.from_pretrained(MODEL_ID, load_denoiser=False, optimize=False)
    return model


@app.get("/api/health")
def health():
    import importlib.util
    return {"status": "ok", "model": MODEL_ID, "model_loaded": model is not None,
            "engine_installed": importlib.util.find_spec("voxcpm") is not None,
            "korva_installed": importlib.util.find_spec("korvatts") is not None,
            "korva_loaded": korva_model is not None,
            "narration_preset": NARRATION_PRESET}


@app.get("/api/baseline-samples")
def baseline_samples():
    samples_directory = ROOT / "evaluation" / "long-form"
    samples_manifest = samples_directory / "samples.json"
    if not samples_manifest.is_file():
        return {"samples": [], "text": ""}
    samples = json.loads(samples_manifest.read_text(encoding="utf-8"))
    samples["samples"] = [sample for sample in samples["samples"]
                          if Path(sample["file"]).name == sample["file"] and (samples_directory / sample["file"]).is_file()]
    return samples


@app.get("/api/training-status")
def training_status():
    import importlib.util
    from datetime import datetime, timezone

    gpu_description = "Không đọc được GPU NVIDIA"
    try:
        gpu_result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total,memory.free,driver_version",
             "--format=csv,noheader"],
            capture_output=True, text=True, timeout=10, check=False,
        )
        if gpu_result.returncode == 0:
            gpu_description = gpu_result.stdout.strip() or gpu_description
    except (OSError, subprocess.TimeoutExpired):
        pass
    technical_test_path = ROOT / "training" / "vieneu" / "smoke-result.json"
    metrics_path = ROOT / "training" / "vieneu" / "smoke-metrics.json"
    technical_test = json.loads(technical_test_path.read_text(encoding="utf-8")) if technical_test_path.exists() else None
    technical_metrics = json.loads(metrics_path.read_text(encoding="utf-8")) if metrics_path.exists() else []
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "gpu": gpu_description,
        "pytorch_installed": importlib.util.find_spec("torch") is not None,
        "korva_installed": importlib.util.find_spec("korvatts") is not None,
        "state": "blocked",
        "training_running": False,
        "technical_test": technical_test,
        "technical_metrics": technical_metrics,
        "blockers": [
            "Giọng ưu tiên Hữu Đạt dùng KorvaTTS ONNX; upstream chưa công bố quy trình fine-tune cho phiên bản đang dùng.",
            "Chưa có dataset training kèm bằng chứng đồng ý của người nói trong bản repo này.",
            "Chưa xác minh cấu hình VoxCPM2 LoRA chạy vừa GPU 8 GB; tài liệu repo ghi ví dụ upstream khoảng 20 GB.",
            "Lượt LoRA 3 bước trên preset Thái Sơn chỉ kiểm tra pipeline; chưa có checkpoint được đánh giá tốt hơn Hữu Đạt để đưa vào ứng dụng.",
        ],
    }


@app.post("/api/generate")
async def generate(
    text: str = Form(...),
    engine: str = Form(NARRATION_PRESET["engine"]),
    voice_id: str = Form(NARRATION_PRESET["voice_id"]),
    voice_description: str = Form(""),
    reference_audio: Optional[UploadFile] = File(None),
    seed: int = Form(42),
    steps: int = Form(10),
):
    text = text.strip()
    if not text or len(text) > MAX_TEXT:
        raise HTTPException(400, f"Văn bản phải có từ 1 đến {MAX_TEXT} ký tự.")
    if len(voice_description) > 500 or not 1 <= steps <= 50 or not 0 <= seed <= 2**32 - 1:
        raise HTTPException(400, "Thông số giọng, số bước hoặc seed không hợp lệ.")
    if engine not in {"voxcpm", "korva"}:
        raise HTTPException(400, "Bộ máy giọng đọc không hợp lệ.")
    if engine == "korva" and voice_id not in KORVA_VOICES:
        raise HTTPException(400, "Giọng Korva không hợp lệ.")
    if engine == "korva" and (voice_description.strip() or (reference_audio and reference_audio.filename)):
        raise HTTPException(400, "Korva chỉ hỗ trợ giọng có sẵn, không hỗ trợ mô tả hoặc giọng mẫu.")
    audio_bytes = None
    if reference_audio and reference_audio.filename:
        audio_bytes = await reference_audio.read(MAX_UPLOAD + 1)
        if not audio_bytes or len(audio_bytes) > MAX_UPLOAD:
            raise HTTPException(400, "Tệp giọng mẫu phải có nội dung và nhỏ hơn 20 MB.")
        try:
            import soundfile as sf
            info = sf.info(io.BytesIO(audio_bytes))
            if info.duration < 1 or info.duration > 60:
                raise ValueError("Giọng mẫu cần dài từ 1 đến 60 giây.")
        except Exception as exc:
            raise HTTPException(400, f"Không đọc được giọng mẫu (WAV, FLAC hoặc OGG): {exc}") from exc

    # Run blocking model inference in a worker so other requests can be served.
    from starlette.concurrency import run_in_threadpool
    try:
        if engine == "korva":
            result = await run_in_threadpool(synthesize_korva, text, voice_id, seed)
        else:
            result = await run_in_threadpool(synthesize, text, voice_description, audio_bytes, seed, steps)
    except ImportError as exc:
        logger.exception("Missing inference dependency")
        raise HTTPException(503, f"Chưa cài bộ máy {engine}. Xem hướng dẫn cài đặt trong README.") from exc
    except Exception as exc:
        logger.exception("Speech generation failed")
        raise HTTPException(500, f"Không tạo được giọng đọc: {exc}") from exc
    return Response(content=result, media_type="audio/wav",
                    headers={"Content-Disposition": 'attachment; filename="viet-voice.wav"'})


def synthesize(text: str, description: str, audio_bytes: Optional[bytes], seed: int, steps: int) -> bytes:
    import numpy as np
    import soundfile as sf
    import torch
    with model_lock, tempfile.TemporaryDirectory(prefix="viet-voice-") as temp_dir:
        engine = get_model()
        reference_path = None
        if audio_bytes is not None:
            # Decode and rewrite to a known WAV format; file is removed on completion.
            audio, rate = sf.read(io.BytesIO(audio_bytes), dtype="float32")
            reference_path = str(Path(temp_dir) / "reference.wav")
            sf.write(reference_path, audio, rate)
        outputs = []
        sample_rate = engine.tts_model.sample_rate
        for index, chunk in enumerate(split_text(text)):
            styled_text = f"({description.strip()}){chunk}" if description.strip() else chunk
            torch.manual_seed((seed + index) % 2**32)
            args = {"text": styled_text, "cfg_value": 2.0,
                    "inference_timesteps": steps}
            if reference_path:
                args["reference_wav_path"] = reference_path
            wav = np.asarray(engine.generate(**args), dtype=np.float32).reshape(-1)
            if not len(wav) or not np.isfinite(wav).all():
                raise ValueError("Mô hình trả về âm thanh rỗng hoặc không hợp lệ.")
            if outputs:
                outputs.append(np.zeros(int(sample_rate * 0.20), dtype=np.float32))
            outputs.append(wav)
        buffer = io.BytesIO()
        sf.write(buffer, np.concatenate(outputs), sample_rate, format="WAV", subtype="PCM_16")
        return buffer.getvalue()


def synthesize_korva(text: str, voice_id: str, seed: int, *, progress_callback=None,
                     speed: float = NARRATION_PRESET["speed"], paragraph_pause: float = 0.8) -> bytes:
    import numpy as np
    import soundfile as sf
    global korva_model
    with model_lock:
        if korva_model is None:
            from korvatts import TTS
            korva_model = TTS(device="cpu", num_threads=NARRATION_PRESET["num_threads"])
        from korvatts.text_processor import chunk_text

        narration_chunks = []
        for paragraph in re.split(r"\n\s*\n", text.strip()):
            for paragraph_chunk_index, paragraph_chunk in enumerate(chunk_text(paragraph.strip(), max_len=300)):
                pause_before = paragraph_pause if paragraph_chunk_index == 0 else NARRATION_PRESET["silence_between_chunks"]
                narration_chunks.append((paragraph_chunk, pause_before))
        if not narration_chunks:
            raise ValueError("Nội dung không có chữ để đọc.")
        if progress_callback:
            progress_callback(0, len(narration_chunks))
        audio_pieces = []
        for chunk_index, (narration_chunk, pause_before) in enumerate(narration_chunks):
            chunk_audio, _ = korva_model.synthesize(
                narration_chunk, voice=voice_id, lang="vi", total_steps=NARRATION_PRESET["total_steps"],
                speed=speed, seed=(seed + chunk_index) % 2**32,
            )
            if audio_pieces:
                audio_pieces.append(np.zeros(int(pause_before * korva_model.sample_rate), dtype=np.float32))
            audio_pieces.append(np.asarray(chunk_audio, dtype=np.float32).reshape(-1))
            if progress_callback:
                progress_callback(chunk_index + 1, len(narration_chunks))
        wav = np.concatenate(audio_pieces)
        if not len(wav) or not np.isfinite(wav).all():
            raise ValueError("Mô hình trả về âm thanh rỗng hoặc không hợp lệ.")
        peak_amplitude = float(np.max(np.abs(wav)))
        if peak_amplitude > 0.98:
            wav = wav * (0.98 / peak_amplitude)
        buffer = io.BytesIO()
        sf.write(buffer, wav, korva_model.sample_rate, format="WAV", subtype="PCM_16")
        return buffer.getvalue()


# Serve the frontend from the same origin when present.
frontend = ROOT / "frontend"
comparison = ROOT / "evaluation" / "so-sanh"
long_form = ROOT / "evaluation" / "long-form"
if long_form.exists():
    app.mount("/long-form", StaticFiles(directory=long_form), name="long-form")
if comparison.exists():
    app.mount("/comparison", StaticFiles(directory=comparison), name="comparison")
if frontend.exists():
    app.mount("/static", StaticFiles(directory=frontend), name="static")

    @app.get("/")
    def index():
        return FileResponse(frontend / "index.html")

    @app.get("/studio")
    def studio():
        return FileResponse(frontend / "studio.html")
