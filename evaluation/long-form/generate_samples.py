import json
import time
from pathlib import Path

import soundfile as sf
from korvatts import TTS

evaluation_directory = Path(__file__).resolve().parent
story_text = (evaluation_directory / "text.txt").read_text(encoding="utf-8").strip()
speech_engine = TTS(device="cpu", num_threads=4)
generated_samples = []
for voice_id, voice_name in [
    ("hoang_nam", "Hoàng Nam"),
    ("huu_dat", "Hữu Đạt"),
    ("thanh_phong", "Thanh Phong"),
]:
    print(f"Generating {voice_id}", flush=True)
    started_at = time.monotonic()
    audio, duration = speech_engine.synthesize(
        story_text, voice=voice_id, lang="vi", total_steps=32,
        speed=0.94, silence_between_chunks=0.4, seed=42,
    )
    audio_filename = f"{voice_id}.wav"
    sf.write(evaluation_directory / audio_filename, audio, speech_engine.sample_rate, subtype="PCM_16")
    audio_information = sf.info(evaluation_directory / audio_filename)
    generated_samples.append({
        "voice_id": voice_id, "name": voice_name, "file": audio_filename,
        "duration_seconds": audio_information.duration,
        "generation_seconds": round(time.monotonic() - started_at, 2),
    })
    (evaluation_directory / "samples.json").write_text(json.dumps({
        "engine": "KorvaTTS 0.1.3", "kind": "pretrained_baseline",
        "training_performed": False, "speed": 0.94, "seed": 42,
        "steps": 32, "text": story_text, "samples": generated_samples,
        "listening_target": "Nam trầm ấm, rõ chữ, nhịp kể có khoảng lặng; chưa được người nghe duyệt.",
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {voice_id}: {audio_information.duration:.2f}s", flush=True)
