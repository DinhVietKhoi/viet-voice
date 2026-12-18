"""Local API for VoxCPM2. Model loading is lazy and inference is serialized."""
from __future__ import annotations

import io
import logging
import os
import re
import tempfile
import threading
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

logger = logging.getLogger(__name__)
app = FastAPI(title="Viet Voice", docs_url="/api/docs")
ROOT = Path(__file__).resolve().parent.parent
MODEL_ID = os.getenv("VIET_VOICE_MODEL", "openbmb/VoxCPM2")
MAX_TEXT = 5000
MAX_UPLOAD = 20 * 1024 * 1024
model = None
korva_model = None
KORVA_VOICES = {"bao_kim", "khanh_vy", "ngoc_huyen", "phuong_linh", "quynh_nhu",
                "gia_bao", "hoang_nam", "huu_dat", "quang_huy", "thanh_phong"}
model_lock = threading.Lock()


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
            "korva_loaded": korva_model is not None}


@app.post("/api/generate")
async def generate(
    text: str = Form(...),
    engine: str = Form("voxcpm"),
    voice_id: str = Form("khanh_vy"),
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


def synthesize_korva(text: str, voice_id: str, seed: int) -> bytes:
    import numpy as np
    import soundfile as sf
    global korva_model
    with model_lock:
        if korva_model is None:
            from korvatts import TTS
            korva_model = TTS(device="cpu")
        wav, _ = korva_model.synthesize(text, voice=voice_id, lang="vi", total_steps=32, seed=seed)
        wav = np.asarray(wav, dtype=np.float32).reshape(-1)
        if not len(wav) or not np.isfinite(wav).all():
            raise ValueError("Mô hình trả về âm thanh rỗng hoặc không hợp lệ.")
        buffer = io.BytesIO()
        sf.write(buffer, wav, korva_model.sample_rate, format="WAV", subtype="PCM_16")
        return buffer.getvalue()


# Serve the frontend from the same origin when present.
frontend = ROOT / "frontend"
comparison = ROOT / "evaluation" / "so-sanh"
if comparison.exists():
    app.mount("/comparison", StaticFiles(directory=comparison), name="comparison")
if frontend.exists():
    app.mount("/static", StaticFiles(directory=frontend), name="static")

    @app.get("/")
    def index():
        return FileResponse(frontend / "index.html")
