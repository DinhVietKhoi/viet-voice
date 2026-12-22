from __future__ import annotations

import io
import json
import math
import re
import threading
import unicodedata
from pathlib import Path

from viet_voice.delivery import DELIVERY_STYLES, apply_delivery_style, find_pauses
from viet_voice.reading_rules import apply_reading_rules

ROOT = Path(__file__).resolve().parent.parent
PRESET_PATH = ROOT / "config" / "narration.json"
if not PRESET_PATH.is_file():
    PRESET_PATH = Path(__file__).resolve().parent / "resources" / "narration.json"
NARRATION_PRESET = json.loads(PRESET_PATH.read_text(encoding="utf-8"))
KORVA_VOICES = {"bao_kim", "khanh_vy", "ngoc_huyen", "phuong_linh", "quynh_nhu",
                "gia_bao", "hoang_nam", "huu_dat", "quang_huy", "thanh_phong"}
DEFAULT_PUNCTUATION_PAUSES = {"comma": 0.2, "sentence": 0.5, "ellipsis": 1.2, "colon": 0.35, "semicolon": 0.35}
model_lock = threading.Lock()
korva_model = None
korva_model_threads = None


def validate_speech_options(punctuation_pauses=None, pronunciation_dictionary=None):
    normalized_pauses = None
    if punctuation_pauses is not None:
        if not isinstance(punctuation_pauses, dict) or any(key not in DEFAULT_PUNCTUATION_PAUSES for key in punctuation_pauses):
            raise ValueError("Khoảng nghỉ chỉ nhận comma, sentence, ellipsis, colon, semicolon.")
        normalized_pauses = {**DEFAULT_PUNCTUATION_PAUSES, **punctuation_pauses}
        for duration in normalized_pauses.values():
            if isinstance(duration, bool) or not isinstance(duration, (int, float)) or not math.isfinite(duration) or not 0 <= duration <= 5:
                raise ValueError("Khoảng nghỉ dấu câu phải là số hữu hạn từ 0 đến 5 giây.")
    normalized_dictionary = None
    if pronunciation_dictionary is not None:
        if not isinstance(pronunciation_dictionary, dict) or len(pronunciation_dictionary) > 200:
            raise ValueError("Từ điển phải là object có tối đa 200 mục.")
        normalized_dictionary = {}
        normalized_keys = []
        total_characters = 0
        for original, pronunciation in pronunciation_dictionary.items():
            if not isinstance(original, str) or not isinstance(pronunciation, str):
                raise ValueError("Tên và cách đọc phải là chuỗi.")
            original = unicodedata.normalize("NFC", original).strip()
            pronunciation = unicodedata.normalize("NFC", pronunciation).strip()
            if not 1 <= len(original) <= 100 or not 1 <= len(pronunciation) <= 200:
                raise ValueError("Tên cần 1–100 ký tự, cách đọc cần 1–200 ký tự.")
            if any(character in original + pronunciation for character in "[]<>\r\n"):
                raise ValueError("Từ điển không nhận markup hoặc xuống dòng.")
            if not any(character.isalnum() for character in original) or not any(character.isalnum() for character in pronunciation):
                raise ValueError("Mỗi mục từ điển phải chứa chữ hoặc số.")
            folded_key = original.casefold()
            if folded_key in normalized_keys:
                raise ValueError("Từ điển có tên trùng sau khi chuẩn hóa Unicode.")
            normalized_keys.append(folded_key)
            normalized_dictionary[original] = pronunciation
            total_characters += len(original) + len(pronunciation)
        if total_characters > 20000:
            raise ValueError("Từ điển vượt 20.000 ký tự.")
    return normalized_pauses, normalized_dictionary


def apply_pronunciation_dictionary(text, pronunciation_dictionary):
    if not pronunciation_dictionary:
        return text
    normalized_text = unicodedata.normalize("NFC", text)
    sorted_terms = sorted(pronunciation_dictionary, key=len, reverse=True)
    alternatives = [f"(?P<term_{index}>{re.escape(term)})" for index, term in enumerate(sorted_terms)]
    term_pattern = re.compile(r"(?<!\w)(?:" + "|".join(alternatives) + r")(?!\w)", re.IGNORECASE)
    replacements = {f"term_{index}": pronunciation_dictionary[term] for index, term in enumerate(sorted_terms)}
    text_parts = re.split(r"(\[pause=[^\]]*(?:\]|$))", normalized_text)
    return "".join(part if part.startswith("[pause=") else term_pattern.sub(
        lambda match: replacements[match.lastgroup], part) for part in text_parts)


def prepare_spoken_text(text, pronunciation_dictionary):
    return apply_reading_rules(apply_pronunciation_dictionary(text, pronunciation_dictionary))


def build_narration_chunks(text, paragraph_pause, punctuation_pauses, chunk_text):
    if punctuation_pauses is None:
        chunks = []
        for paragraph in re.split(r"\n\s*\n", text.strip()):
            for chunk_index, chunk in enumerate(chunk_text(paragraph.strip(), max_len=300)):
                pause_before = paragraph_pause if chunk_index == 0 else NARRATION_PRESET["silence_between_chunks"]
                chunks.append((chunk, pause_before))
        return chunks
    boundary_pattern = re.compile(r'\[pause=([^\]]*)s\]|\n\s*\n|(?:…+|\.{3,}|[,.!?;:]+)[”’"\')\]]*')
    chunks = []
    pending_pause = 0.0
    segment_start = 0
    for boundary in boundary_pattern.finditer(text):
        marker = boundary.group(0)
        if marker.startswith(".") and marker == "." and boundary.start() > 0 and boundary.end() < len(text):
            if text[boundary.start() - 1].isalnum() and text[boundary.end()].isalnum():
                continue
        if marker.startswith(",") and boundary.start() > 0 and boundary.end() < len(text):
            if text[boundary.start() - 1].isdigit() and text[boundary.end()].isdigit():
                continue
        if boundary.group(1) is not None:
            try:
                pause_duration = float(boundary.group(1))
            except ValueError as exc:
                raise ValueError("Ký hiệu nghỉ phải có dạng [pause=1.5s].") from exc
            if not math.isfinite(pause_duration) or not 0 <= pause_duration <= 10:
                raise ValueError("Ký hiệu nghỉ phải từ 0 đến 10 giây.")
            segment_end = boundary.start()
        elif marker.startswith("\n"):
            pause_duration = paragraph_pause
            segment_end = boundary.start()
        else:
            punctuation_key = "ellipsis" if marker.startswith(("…", "...")) else {
                ",": "comma", ":": "colon", ";": "semicolon"}.get(marker[0], "sentence")
            pause_duration = punctuation_pauses[punctuation_key]
            segment_end = boundary.end()
        segment = text[segment_start:segment_end].strip()
        if "[pause=" in segment:
            raise ValueError("Ký hiệu nghỉ phải có dạng [pause=1.5s].")
        segment_chunks = chunk_text(segment, max_len=300) if any(character.isalnum() for character in segment) else []
        for chunk_index, chunk in enumerate(segment_chunks):
            chunks.append((chunk, pending_pause if chunk_index == 0 else NARRATION_PRESET["silence_between_chunks"]))
        pending_pause = pause_duration if segment_chunks or boundary.group(1) is not None else max(pending_pause, pause_duration)
        segment_start = boundary.end()
    remaining_text = text[segment_start:].strip()
    if "[pause=" in remaining_text:
        raise ValueError("Ký hiệu nghỉ phải có dạng [pause=1.5s].")
    if any(character.isalnum() for character in remaining_text):
        for chunk_index, chunk in enumerate(chunk_text(remaining_text, max_len=300)):
            chunks.append((chunk, pending_pause if chunk_index == 0 else NARRATION_PRESET["silence_between_chunks"]))
    return chunks


TAKE_LIMIT = 4
DRAFT_STEPS = 8
LONGEST_NATURAL_PAUSE = 0.8


def choose_take_seed(model, text, voice_id, speed, seed):
    best_seed, shortest_pause = seed, math.inf
    for take in range(TAKE_LIMIT):
        take_seed = (seed + take * 1_000_003) % 2**32
        draft, _ = model.synthesize(text, voice=voice_id, lang="vi", total_steps=DRAFT_STEPS, speed=speed, seed=take_seed)
        pauses = find_pauses(draft.reshape(-1), model.sample_rate)
        longest_pause = max(((end - start) / model.sample_rate for start, end in pauses), default=0.0)
        if longest_pause < shortest_pause:
            best_seed, shortest_pause = take_seed, longest_pause
        if longest_pause <= LONGEST_NATURAL_PAUSE:
            break
    return best_seed


def synthesize_korva(text: str, voice_id: str, seed: int, *, progress_callback=None,
                     speed: float = NARRATION_PRESET["speed"], paragraph_pause: float = 0.8,
                     punctuation_pauses=None, pronunciation_dictionary=None, num_threads=None,
                     delivery_style: str = "tu_nhien") -> bytes:
    import numpy as np
    import soundfile as sf

    global korva_model, korva_model_threads
    if num_threads is None:
        num_threads = NARRATION_PRESET["num_threads"]
    if isinstance(num_threads, bool) or not isinstance(num_threads, int) or not 1 <= num_threads <= 64:
        raise ValueError("Số CPU threads phải là số nguyên từ 1 đến 64.")
    punctuation_pauses, pronunciation_dictionary = validate_speech_options(punctuation_pauses, pronunciation_dictionary)
    if voice_id not in KORVA_VOICES:
        raise ValueError("Giọng Korva không hợp lệ.")
    if delivery_style not in DELIVERY_STYLES:
        raise ValueError("Kiểu đọc không hợp lệ.")
    if not isinstance(text, str) or not text.strip() or len(text) > 20000:
        raise ValueError("Văn bản cần 1–20.000 ký tự.")
    if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= 2**32 - 1:
        raise ValueError("Seed không hợp lệ.")
    if isinstance(speed, bool) or not isinstance(speed, (int, float)) or not math.isfinite(speed) or not 0.7 <= speed <= 1.3:
        raise ValueError("Tốc độ phải từ 0,7 đến 1,3.")
    if isinstance(paragraph_pause, bool) or not isinstance(paragraph_pause, (int, float)) or not math.isfinite(paragraph_pause) or not 0.2 <= paragraph_pause <= 2:
        raise ValueError("Khoảng nghỉ đoạn phải từ 0,2 đến 2 giây.")
    if len(apply_pronunciation_dictionary(text, pronunciation_dictionary)) > 20000:
        raise ValueError("Văn bản sau khi áp dụng từ điển vượt 20.000 ký tự.")
    spoken_text, _ = prepare_spoken_text(text, pronunciation_dictionary)
    with model_lock:
        if korva_model is None or korva_model_threads != num_threads:
            from korvatts import TTS

            korva_model = None
            korva_model_threads = None
            korva_model = TTS(device="cpu", num_threads=num_threads)
            korva_model_threads = num_threads
        from korvatts.text_processor import chunk_text

        narration_chunks = build_narration_chunks(spoken_text, paragraph_pause, punctuation_pauses, chunk_text)
        if not narration_chunks:
            raise ValueError("Nội dung không có chữ để đọc.")
        if progress_callback:
            progress_callback(0, len(narration_chunks))
        audio_pieces = []
        for chunk_index, (narration_chunk, pause_before) in enumerate(narration_chunks):
            take_seed = choose_take_seed(korva_model, narration_chunk, voice_id, speed, (seed + chunk_index) % 2**32)
            chunk_audio, _ = korva_model.synthesize(
                narration_chunk, voice=voice_id, lang="vi", total_steps=NARRATION_PRESET["total_steps"],
                speed=speed, seed=take_seed,
            )
            chunk_audio = np.asarray(chunk_audio, dtype=np.float32).reshape(-1)
            if not len(chunk_audio) or not np.isfinite(chunk_audio).all():
                raise ValueError("Mô hình trả về âm thanh rỗng hoặc không hợp lệ.")
            chunk_audio = apply_delivery_style(chunk_audio, korva_model.sample_rate, delivery_style)
            if audio_pieces and pause_before:
                audio_pieces.append(np.zeros(int(pause_before * korva_model.sample_rate), dtype=np.float32))
            audio_pieces.append(chunk_audio)
            if progress_callback:
                progress_callback(chunk_index + 1, len(narration_chunks))
        wav = np.concatenate(audio_pieces)
        peak_amplitude = float(np.max(np.abs(wav)))
        if peak_amplitude > 0.98:
            wav = wav * (0.98 / peak_amplitude)
        buffer = io.BytesIO()
        sf.write(buffer, wav, korva_model.sample_rate, format="WAV", subtype="PCM_16")
        return buffer.getvalue()
