from __future__ import annotations

import argparse
from contextlib import contextmanager, redirect_stdout
import hashlib
import importlib.metadata
import io
import json
import os
import re
import sys
import time
import uuid
from pathlib import Path

from viet_voice import speech


@contextmanager
def lock_output_directory(output_directory):
    lock_path = Path(output_directory) / ".viet-voice-batch.lock"
    lock_file = lock_path.open("a+b")
    try:
        lock_file.seek(0, os.SEEK_END)
        if lock_file.tell() == 0:
            lock_file.write(b"0")
            lock_file.flush()
        lock_file.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError("Thư mục đang được một batch khác sử dụng.") from exc
        try:
            yield
        finally:
            lock_file.seek(0)
            if os.name == "nt":
                msvcrt.locking(lock_file.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
    finally:
        lock_file.close()


def lower_process_priority():
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        kernel_library = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel_library.GetCurrentProcess.restype = wintypes.HANDLE
        kernel_library.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel_library.SetPriorityClass.restype = wintypes.BOOL
        if not kernel_library.SetPriorityClass(kernel_library.GetCurrentProcess(), 0x00004000):
            raise ctypes.WinError(ctypes.get_last_error())
    else:
        os.nice(5)


def process_sentence_audio(audio_bytes, sample_rate, trim, normalize, sentence_id):
    import math
    import numpy as np
    import soundfile as sf

    audio_info = sf.info(io.BytesIO(audio_bytes))
    if audio_info.frames <= 0 or audio_info.format != "WAV" or audio_info.channels != 1:
        raise ValueError(f"Câu {sentence_id}: bộ tổng hợp phải trả WAV mono không rỗng.")
    audio_samples, original_rate = sf.read(io.BytesIO(audio_bytes), dtype="float32")
    if audio_info.samplerate != sample_rate:
        from scipy.signal import resample_poly

        common_divisor = math.gcd(original_rate, sample_rate)
        audio_samples = resample_poly(audio_samples, sample_rate // common_divisor, original_rate // common_divisor)
    if not len(audio_samples) or not np.isfinite(audio_samples).all():
        raise ValueError(f"Câu {sentence_id}: âm thanh không hợp lệ.")
    trimmed_start = 0
    trimmed_end = 0
    peak_amplitude = float(np.max(np.abs(audio_samples)))
    if peak_amplitude == 0:
        raise ValueError(f"Câu {sentence_id}: âm thanh chỉ có im lặng.")
    if trim and peak_amplitude > 0:
        threshold_amplitude = peak_amplitude * 10 ** (-50 / 20)
        active_indices = np.flatnonzero(np.abs(audio_samples) > threshold_amplitude)
        if len(active_indices):
            edge_padding = int(sample_rate * .05)
            trimmed_start = max(0, int(active_indices[0]) - edge_padding)
            last_sample = min(len(audio_samples), int(active_indices[-1]) + 1 + edge_padding)
            trimmed_end = len(audio_samples) - last_sample
            audio_samples = audio_samples[trimmed_start:last_sample]
    peak_amplitude = float(np.max(np.abs(audio_samples)))
    amplitude_gain = 1.0
    if peak_amplitude > 0:
        if normalize == "peak":
            amplitude_gain = .98 / peak_amplitude
        elif peak_amplitude > .999:
            amplitude_gain = .999 / peak_amplitude
    audio_samples = audio_samples.astype(np.float64) * amplitude_gain
    audio_buffer = io.BytesIO()
    sf.write(audio_buffer, audio_samples, sample_rate, format="WAV", subtype="PCM_16")
    return audio_buffer.getvalue(), {"amplitude_gain": amplitude_gain, "trimmed_start_seconds": trimmed_start / sample_rate,
                                    "trimmed_end_seconds": trimmed_end / sample_rate,
                                    "trim_threshold_db_relative_peak": -50, "edge_padding_seconds": .05}


def fingerprint_engine(voice_id):
    from korvatts.assets import DEFAULT_HF_REPO, ENV_HF_REPO, is_valid_assets_dir, resolve_assets_dir

    try:
        assets_directory = resolve_assets_dir(auto_download=False)
    except FileNotFoundError:
        if os.environ.get("KORVATTS_ASSETS_DIR"):
            raise
        from huggingface_hub import snapshot_download

        try:
            assets_directory = Path(snapshot_download(repo_id=os.environ.get(ENV_HF_REPO, DEFAULT_HF_REPO), local_files_only=True))
            if not is_valid_assets_dir(assets_directory):
                assets_directory = resolve_assets_dir()
        except FileNotFoundError:
            assets_directory = resolve_assets_dir()
    if speech.korva_model is not None:
        assets_directory = speech.korva_model.assets_dir
    voice_style_path = assets_directory / "voice_styles" / f"{voice_id}.json"
    if not voice_style_path.is_file():
        raise FileNotFoundError(f"Không có voice style {voice_id} trong model assets.")
    asset_paths = sorted((assets_directory / "onnx").iterdir())
    asset_paths.append(voice_style_path)
    fingerprint = hashlib.sha256()
    for asset_path in asset_paths:
        if asset_path.is_file():
            fingerprint.update(asset_path.name.encode("utf-8"))
            with asset_path.open("rb") as asset_file:
                for block in iter(lambda: asset_file.read(1024 * 1024), b""):
                    fingerprint.update(block)
    fingerprint.update(Path(speech.__file__).read_bytes())
    for module_name in ("reading_rules.py", "delivery.py"):
        fingerprint.update(Path(speech.__file__).with_name(module_name).read_bytes())
    fingerprint.update(Path(__file__).read_bytes())
    fingerprint.update(importlib.metadata.version("korvatts").encode("utf-8"))
    fingerprint.update(json.dumps(speech.NARRATION_PRESET, sort_keys=True).encode("utf-8"))
    return fingerprint.hexdigest()


def synthesize_batch(sentences, output_directory, *, voice_id="huu_dat", speed=speech.NARRATION_PRESET["speed"],
                     paragraph_pause=0.8, seed=42, punctuation_pauses=None, pronunciation_dictionary=None,
                     sample_rate=48000, threads=8, trim=True, normalize="peak", low_priority=False,
                     delivery_style="tu_nhien", progress_callback=None, synthesis_function=None, engine_fingerprint=None):
    import soundfile as sf

    if not isinstance(sentences, list) or not sentences:
        raise ValueError("Đầu vào phải là danh sách câu không rỗng.")
    punctuation_pauses, pronunciation_dictionary = speech.validate_speech_options(punctuation_pauses, pronunciation_dictionary)
    if voice_id not in speech.KORVA_VOICES:
        raise ValueError("Giọng Korva không hợp lệ.")
    if delivery_style not in speech.DELIVERY_STYLES:
        raise ValueError("Kiểu đọc không hợp lệ.")
    import math

    if isinstance(speed, bool) or not isinstance(speed, (int, float)) or not math.isfinite(speed) or not 0.7 <= speed <= 1.3:
        raise ValueError("Tốc độ phải từ 0,7 đến 1,3.")
    if isinstance(paragraph_pause, bool) or not isinstance(paragraph_pause, (int, float)) or not math.isfinite(paragraph_pause) or not 0.2 <= paragraph_pause <= 2:
        raise ValueError("Khoảng nghỉ đoạn phải từ 0,2 đến 2 giây.")
    if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= 2**32 - 1:
        raise ValueError("Seed không hợp lệ.")
    if isinstance(sample_rate, bool) or not isinstance(sample_rate, int) or not 8000 <= sample_rate <= 192000:
        raise ValueError("Sample rate phải là số nguyên từ 8000 đến 192000.")
    if isinstance(threads, bool) or not isinstance(threads, int) or not 1 <= threads <= 64:
        raise ValueError("Số CPU threads phải là số nguyên từ 1 đến 64.")
    if not isinstance(trim, bool) or not isinstance(low_priority, bool) or normalize not in ("peak", "none"):
        raise ValueError("Trim/low_priority phải là boolean; normalize chỉ nhận peak hoặc none.")
    prepared_sentences = []
    sentence_ids = []
    for index, sentence in enumerate(sentences):
        sentence_id = f"{index + 1:04d}"
        sentence_text = sentence
        input_metadata = {}
        if isinstance(sentence, dict):
            if "id" not in sentence or "text" not in sentence:
                raise ValueError("Mỗi object câu cần có id và text.")
            sentence_id, sentence_text = sentence["id"], sentence["text"]
            try:
                extra_fields = {key: value for key, value in sentence.items() if key not in ("id", "text")}
                input_metadata = json.loads(json.dumps(extra_fields, ensure_ascii=False, allow_nan=False))
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Câu {sentence_id}: metadata phải là dữ liệu JSON hợp lệ.") from exc
        if not isinstance(sentence_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", sentence_id):
            raise ValueError("ID chỉ nhận chữ ASCII, số, _ và -, tối đa 64 ký tự.")
        if sentence_id.upper() in ["CON", "PRN", "AUX", "NUL", *[f"COM{number}" for number in range(1, 10)], *[f"LPT{number}" for number in range(1, 10)]]:
            raise ValueError("ID trùng tên tệp dành riêng của Windows.")
        if sentence_id.casefold() in sentence_ids:
            raise ValueError("ID câu phải duy nhất, không phân biệt hoa thường.")
        if not isinstance(sentence_text, str) or not sentence_text.strip() or len(sentence_text) > 20000:
            raise ValueError("Mỗi câu cần 1–20.000 ký tự.")
        sentence_ids.append(sentence_id.casefold())
        prepared_sentences.append((sentence_id, sentence_text, input_metadata))
    output_directory = Path(output_directory).resolve()
    output_directory.mkdir(parents=True, exist_ok=True)
    if low_priority:
        lower_process_priority()
    batch_lock = lock_output_directory(output_directory)
    batch_lock.__enter__()
    temporary_paths = []
    try:
        result_path = output_directory / "batch-result.json"
        if result_path.exists():
            try:
                previous_results = json.loads(result_path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise ValueError("batch-result.json cũ không đọc được; không ghi đè.") from exc
            if not isinstance(previous_results, list) or any(not isinstance(item, dict) or item.get("format") != "viet-voice-batch-v1" for item in previous_results):
                raise ValueError("batch-result.json đã có và không thuộc Viet Voice; không ghi đè.")
        if synthesis_function is None:
            synthesis_function = speech.synthesize_korva
        if engine_fingerprint is None:
            engine_fingerprint = fingerprint_engine(voice_id)
        configuration = {"voice_id": voice_id, "speed": speed, "paragraph_pause": paragraph_pause, "seed": seed,
                         "sample_rate": sample_rate, "delivery_style": delivery_style,
                         "threads": threads, "trim": trim, "normalize": normalize,
                         "processing": {"trim_threshold_db_relative_peak": -50, "edge_padding_seconds": .05, "peak_target": .98},
                         "punctuation_pauses": punctuation_pauses, "pronunciation_dictionary": pronunciation_dictionary,
                         "engine_fingerprint": engine_fingerprint, "preset": speech.NARRATION_PRESET}
        audio_configuration = {key: value for key, value in configuration.items() if key != "pronunciation_dictionary"}
        results = []
        for sentence_id, sentence_text, input_metadata in prepared_sentences:
            sentence_started_at = time.monotonic()
            effective_seed = (seed + int.from_bytes(hashlib.sha256(sentence_id.encode("utf-8")).digest()[:4], "big")) % 2**32
            synthesis_text, reading_warnings = speech.prepare_spoken_text(sentence_text, pronunciation_dictionary)
            spoken_text = synthesis_text
            if punctuation_pauses is not None:
                spoken_text = re.sub(r"\[pause=[^\]]*s\]", " ", spoken_text)
                spoken_text = re.sub(r"[ \t]+", " ", spoken_text).strip()
            audio_path = output_directory / f"{sentence_id}.wav"
            metadata_path = output_directory / f"{sentence_id}.viet-voice.json"
            metadata = None
            if metadata_path.exists():
                try:
                    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
                except (ValueError, OSError) as exc:
                    raise ValueError(f"Metadata không đọc được: {metadata_path.name}; không ghi đè tệp cũ.") from exc
                if not isinstance(metadata, dict) or metadata.get("format") != "viet-voice-batch-v1" or metadata.get("id") != sentence_id:
                    raise ValueError(f"Metadata không thuộc batch: {metadata_path.name}.")
            elif audio_path.exists():
                raise ValueError(f"Tệp {audio_path.name} đã có nhưng không có metadata sở hữu; không ghi đè.")
            cache_key = hashlib.sha256(json.dumps({"synthesis_text": synthesis_text, "effective_seed": effective_seed,
                                                   "configuration": audio_configuration}, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
            cached = False
            if metadata and audio_path.is_file() and metadata.get("cache_key") == cache_key:
                try:
                    audio_hash = hashlib.sha256(audio_path.read_bytes()).hexdigest()
                    audio_info = sf.info(str(audio_path))
                    cached = (metadata.get("sha256") == audio_hash and audio_info.frames > 0 and audio_info.format == "WAV"
                              and audio_info.channels == 1 and audio_info.subtype == "PCM_16" and audio_info.samplerate == sample_rate
                              and audio_info.duration == metadata.get("duration_seconds"))
                except (OSError, RuntimeError):
                    cached = False
            if not cached:
                try:
                    audio_bytes = synthesis_function(sentence_text, voice_id, effective_seed, speed=speed, paragraph_pause=paragraph_pause,
                                                     punctuation_pauses=punctuation_pauses, pronunciation_dictionary=pronunciation_dictionary,
                                                     num_threads=threads, delivery_style=delivery_style)
                except Exception as exc:
                    raise RuntimeError(f"Câu {sentence_id}: {exc}") from exc
                try:
                    audio_bytes, processing_result = process_sentence_audio(audio_bytes, sample_rate, trim, normalize, sentence_id)
                except (ValueError, RuntimeError, OSError) as exc:
                    raise RuntimeError(f"Câu {sentence_id}: {exc}") from exc
                audio_info = sf.info(io.BytesIO(audio_bytes))
                metadata = {"format": "viet-voice-batch-v1", "id": sentence_id, "text": sentence_text,
                            "file": audio_path.name, "duration_seconds": audio_info.duration,
                            "text_goc": sentence_text, "text_doc": spoken_text, "sample_rate": sample_rate,
                            "effective_seed": effective_seed,
                            "processing_result": processing_result,
                            "sha256": hashlib.sha256(audio_bytes).hexdigest(), "configuration": configuration, "cache_key": cache_key}
                temporary_audio = output_directory / f".{sentence_id}.{uuid.uuid4().hex}.wav.tmp"
                temporary_paths.append(temporary_audio)
                temporary_audio.write_bytes(audio_bytes)
            metadata.update({"text": sentence_text, "text_goc": sentence_text, "text_doc": spoken_text,
                             "reading_warnings": reading_warnings,
                             "input_metadata": input_metadata,
                             "effective_seed": effective_seed, "configuration": configuration, "cache_key": cache_key})
            temporary_metadata = output_directory / f".{sentence_id}.{uuid.uuid4().hex}.json.tmp"
            temporary_paths.append(temporary_metadata)
            temporary_metadata.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(temporary_metadata, metadata_path)
            if not cached:
                os.replace(temporary_audio, audio_path)
            result = {**input_metadata, **metadata, "file": str(audio_path), "path": str(audio_path), "dur": metadata["duration_seconds"],
                      "cached": cached, "elapsed_seconds": time.monotonic() - sentence_started_at}
            results.append(result)
            if progress_callback:
                progress_callback(result)
        temporary_result_path = output_directory / f".batch-result.{uuid.uuid4().hex}.tmp"
        temporary_paths.append(temporary_result_path)
        temporary_result_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temporary_result_path, result_path)
        return results
    finally:
        for temporary_path in temporary_paths:
            temporary_path.unlink(missing_ok=True)
        batch_lock.__exit__(None, None, None)


def run(items, out_dir, *, voice="huu_dat", speed=speech.NARRATION_PRESET["speed"], sr=48000,
        dict_path=None, seed=42, threads=8, trim=True, normalize="peak", **options):
    pronunciation_dictionary = options.pop("pronunciation_dictionary", None)
    if dict_path is not None:
        if pronunciation_dictionary is not None:
            raise ValueError("Chỉ truyền dict_path hoặc pronunciation_dictionary.")
        pronunciation_dictionary = json.loads(Path(dict_path).read_text(encoding="utf-8-sig"))
    return synthesize_batch(items, out_dir, voice_id=voice, speed=speed, sample_rate=sr,
                            pronunciation_dictionary=pronunciation_dictionary, seed=seed, threads=threads,
                            trim=trim, normalize=normalize, **options)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Đọc danh sách câu thành WAV riêng, có cache và thời lượng.")
    parser.add_argument("--in", "--input", dest="input", required=True, type=Path)
    parser.add_argument("--out", "--output", dest="output", required=True, type=Path)
    parser.add_argument("--voice", default="huu_dat")
    parser.add_argument("--speed", type=float, default=speech.NARRATION_PRESET["speed"])
    parser.add_argument("--paragraph-pause", type=float, default=0.8)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--pauses", type=Path)
    parser.add_argument("--dict", "--dictionary", dest="dictionary", type=Path)
    parser.add_argument("--sample-rate", "--sr", type=int, default=48000)
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--trim", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--normalize", choices=["peak", "none"], default="peak")
    parser.add_argument("--style", choices=list(speech.DELIVERY_STYLES), default="tu_nhien")
    parser.add_argument("--low-priority", action="store_true")
    parser.add_argument("--log-format", choices=["json", "lines"], default="json")
    arguments = parser.parse_args()
    cli_stdout = sys.stdout
    batch_started_at = time.monotonic()
    def print_progress(result):
        cache_label = "cache" if result["cached"] else "moi"
        print(f'{result["id"]} {result["dur"]:.3f}s {cache_label} {result["elapsed_seconds"]:.3f}s', file=cli_stdout, flush=True)
    try:
        with redirect_stdout(sys.stderr):
            results = synthesize_batch(json.loads(arguments.input.read_text(encoding="utf-8-sig")), arguments.output,
                                       voice_id=arguments.voice, speed=arguments.speed, paragraph_pause=arguments.paragraph_pause,
                                       seed=arguments.seed, sample_rate=arguments.sample_rate,
                                       threads=arguments.threads, trim=arguments.trim, normalize=arguments.normalize,
                                       low_priority=arguments.low_priority, delivery_style=arguments.style,
                                       progress_callback=print_progress if arguments.log_format == "lines" else None,
                                       punctuation_pauses=json.loads(arguments.pauses.read_text(encoding="utf-8-sig")) if arguments.pauses else None,
                                       pronunciation_dictionary=json.loads(arguments.dictionary.read_text(encoding="utf-8-sig")) if arguments.dictionary else None)
        if arguments.log_format == "json":
            print(json.dumps(results, ensure_ascii=False, indent=2))
        else:
            cached_count = sum(result["cached"] for result in results)
            print(f'Tong {len(results)} cau {sum(result["dur"] for result in results):.3f}s audio '
                  f'{cached_count} cache {len(results) - cached_count} moi {time.monotonic() - batch_started_at:.3f}s')
    except (ValueError, OSError, RuntimeError, ImportError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
