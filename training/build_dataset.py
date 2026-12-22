from __future__ import annotations

import argparse
import json
import sys
import tarfile
import urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from viet_voice.delivery import find_pauses

DATASET_URL = "https://huggingface.co/datasets/espnet/yodas2/resolve/main/data/{shard}/audio/{part}.tar.gz"
SOURCES = {
    ("vi000", "00000404"): {"GenJjQnQVjU": "truyen_ma"},
    ("vi101", "00000217"): {"Wq5mpeH5qak": "truyen_ma"},
    ("vi101", "00000372"): {"9by7dLTc7zM": "ke_chuyen"},
    ("vi000", "00000414"): {"JNxDCYYXhdE": "ke_chuyen"},
    ("vi100", "00000034"): {"gpUmSZIKFtk": "ke_chuyen", "gIN42AzYLHy": "tin_tuc", "gK3wee8qdWu": "tin_tuc"},
    ("vi100", "00000230"): {"RDFLvtIY0b4": "ke_chuyen", "Ro-BjPPk1H8": "tin_tuc"},
    ("vi100", "00000060"): {"u8cJrh2G2TY": "ke_chuyen", "u_RARPM4scA": "tin_tuc", "uAi_of2c2WU": "tin_tuc"},
}
SKIPPED_START_SECONDS = 60
SKIPPED_END_SECONDS = 45
LONGEST_CLIP_SECONDS = 14


def download_sources(source_dir):
    for (shard, part), videos in SOURCES.items():
        missing = {f"{video_id}.wav" for video_id in videos if not (source_dir / f"{video_id}.wav").is_file()}
        if not missing:
            continue
        print(f"Tải {shard}/{part}: {', '.join(sorted(missing))}", flush=True)
        with urllib.request.urlopen(DATASET_URL.format(shard=shard, part=part), timeout=120) as response:
            with tarfile.open(fileobj=response, mode="r|gz") as archive:
                for member in archive:
                    file_name = Path(member.name).name
                    if not member.isfile() or file_name not in missing:
                        continue
                    partial_path = source_dir / f"{file_name}.part"
                    with partial_path.open("wb") as partial_file:
                        extracted = archive.extractfile(member)
                        while block := extracted.read(1 << 20):
                            partial_file.write(block)
                    partial_path.replace(source_dir / file_name)
                    missing.discard(file_name)
                    if not missing:
                        break
        if missing:
            raise RuntimeError(f"Không tìm thấy trong {shard}/{part}: {', '.join(sorted(missing))}")


def cut_clips(audio, sample_rate):
    start_limit = SKIPPED_START_SECONDS * sample_rate
    end_limit = len(audio) - SKIPPED_END_SECONDS * sample_rate
    middles = [(start + end) // 2 for start, end in find_pauses(audio, sample_rate, 0.25)]
    cuts = [middle for middle in middles if start_limit < middle < end_limit]
    clips = []
    if not cuts:
        return clips
    clip_start = last_cut = cuts[0]
    for cut in cuts[1:]:
        if (cut - clip_start) / sample_rate > LONGEST_CLIP_SECONDS:
            if 3 <= (last_cut - clip_start) / sample_rate <= LONGEST_CLIP_SECONDS:
                clips.append((clip_start, last_cut))
            clip_start = last_cut
        last_cut = cut
    return clips


def write_clips(source_dir, clip_dir):
    rows = []
    for videos in SOURCES.values():
        for video_id, style in videos.items():
            audio, sample_rate = sf.read(source_dir / f"{video_id}.wav", dtype="float32", always_2d=True)
            audio = audio.mean(axis=1)
            clips = cut_clips(audio, sample_rate)
            for index, (start, end) in enumerate(clips):
                clip = audio[start:end]
                clip_path = clip_dir / f"{video_id}_{index:03d}.wav"
                sf.write(clip_path, clip / max(1e-3, float(np.abs(clip).max())) * 0.9, sample_rate)
                rows.append({"audio": clip_path.name, "style": style, "source": video_id,
                             "start": round(start / sample_rate, 2), "duration": round((end - start) / sample_rate, 2)})
            print(f"{style} {video_id}: {len(clips)} đoạn", flush=True)
    return rows


def read_finished_labels(labels_path):
    if not labels_path.is_file():
        return set()
    lines = labels_path.read_text(encoding="utf-8", errors="replace").splitlines()
    labels = []
    for index, line in enumerate(lines):
        try:
            labels.append(json.loads(line))
        except json.JSONDecodeError:
            if index != len(lines) - 1:
                raise
    labels_path.write_text("".join(json.dumps(label, ensure_ascii=False) + "\n" for label in labels), encoding="utf-8")
    return {label["audio"] for label in labels}


def transcribe_clips(rows, clip_dir, labels_path, device, whisper_model):
    from faster_whisper import WhisperModel

    finished = read_finished_labels(labels_path)
    model = WhisperModel(whisper_model, device=device, compute_type="int8" if device == "cpu" else "float16")
    with labels_path.open("a", encoding="utf-8") as labels_file:
        for row in rows:
            if row["audio"] in finished:
                continue
            segments = list(model.transcribe(str(clip_dir / row["audio"]), language="vi", beam_size=5, temperature=0,
                                             condition_on_previous_text=False)[0])
            label = {**row, "text": " ".join(segment.text.strip() for segment in segments),
                     "logprob": round(min((segment.avg_logprob for segment in segments), default=-9), 3)}
            labels_file.write(json.dumps(label, ensure_ascii=False) + "\n")
            labels_file.flush()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Tải, cắt và chép lời dữ liệu học cách kể từ YODAS2 (CC BY 3.0).")
    parser.add_argument("--out", type=Path, default=Path("local-data/train"))
    parser.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    parser.add_argument("--skip-transcribe", action="store_true")
    parser.add_argument("--whisper-model", default="large-v3-turbo", help="Tên model faster-whisper hoặc thư mục đã tải")
    arguments = parser.parse_args()
    source_dir, clip_dir = arguments.out / "source", arguments.out / "clips"
    source_dir.mkdir(parents=True, exist_ok=True)
    clip_dir.mkdir(parents=True, exist_ok=True)
    download_sources(source_dir)
    rows = write_clips(source_dir, clip_dir)
    (arguments.out / "clips.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Tổng {len(rows)} đoạn")
    if not arguments.skip_transcribe:
        transcribe_clips(rows, clip_dir, arguments.out / "labels.jsonl", arguments.device,
                         arguments.whisper_model)


if __name__ == "__main__":
    main()
