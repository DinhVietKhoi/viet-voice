from __future__ import annotations

import numpy as np

DELIVERY_STYLES = {
    "tu_nhien": None,
    "truyen_ma": {"short": 0.08, "medium": 0.55, "long": 0.75, "longest": 0.95, "phrase_pitch": 1.9, "syllable_pitch": 1.3},
    "ke_chuyen": {"short": 0.08, "medium": 0.5, "long": 0.65, "longest": 0.85, "phrase_pitch": 1.7, "syllable_pitch": 1.2},
    "tin_tuc": {"short": 0.08, "medium": 0.4, "long": 0.55, "longest": 0.7, "phrase_pitch": 1.4, "syllable_pitch": 1.2},
}
FRAME_SECONDS = 0.01


def find_pauses(audio, sample_rate, shortest=0.12):
    window, hop = int(sample_rate * 0.03), int(sample_rate * FRAME_SECONDS)
    if len(audio) <= window:
        return []
    energy = np.concatenate([[0.0], np.cumsum(audio.astype(np.float64) ** 2)])
    starts = np.arange(0, len(audio) - window, hop)
    levels = 10 * np.log10((energy[starts + window] - energy[starts]) / window + 1e-10)
    quiet = levels <= np.percentile(levels, 90) - 35
    edges = np.flatnonzero(np.diff(np.concatenate([[0], quiet.astype(int), [0]]))).reshape(-1, 2)
    return [(start * hop + window // 2, end * hop + window // 2) for start, end in edges
            if (end - start) * FRAME_SECONDS >= shortest and start > 0 and end < len(quiet)]


def shape_pauses(audio, sample_rate, style):
    audio = audio.astype(np.float64)
    pieces = []
    position = 0
    fade_length = max(1, int(0.01 * sample_rate))
    fade_in_next = False

    def take(start, end, fade_in, fade_out):
        piece = audio[start:end].copy()
        length = min(fade_length, len(piece))
        if fade_in and length:
            piece[:length] *= np.linspace(0, 1, length)
        if fade_out and length:
            piece[-length:] *= np.linspace(1, 0, length)
        return piece

    for start, end in find_pauses(audio, sample_rate):
        duration = (end - start) / sample_rate
        if duration < 0.3:
            target = min(duration, style["short"])
        elif duration < 0.7:
            target = duration * style["medium"]
        else:
            target = min(duration * style["long"], style["longest"])
        kept = int(target * sample_rate / 2)
        pieces.append(take(position, start + kept, fade_in_next, True))
        position = end - kept
        fade_in_next = True
    pieces.append(take(position, len(audio), fade_in_next, False))
    return np.concatenate(pieces)


def shape_pitch(audio, sample_rate, style):
    import pyworld

    audio = np.ascontiguousarray(audio, dtype=np.float64)
    period = FRAME_SECONDS * 500
    pitch, times = pyworld.dio(audio, sample_rate, f0_floor=60, f0_ceil=400, frame_period=period)
    pitch = pyworld.stonemask(audio, pitch, times, sample_rate)
    voiced = pitch > 0
    if voiced.sum() < 20:
        return audio
    envelope = pyworld.cheaptrick(audio, pitch, times, sample_rate)
    aperiodicity = pyworld.d4c(audio, pitch, times, sample_rate)
    center = np.median(pitch[voiced])
    semitones = np.zeros_like(pitch)
    semitones[voiced] = 12 * np.log2(pitch[voiced] / center)
    shaped = semitones.copy()
    cuts = [0.0] + [edge / sample_rate for pause in find_pauses(audio, sample_rate) for edge in pause] + [len(audio) / sample_rate]
    for start, end in zip(cuts[::2], cuts[1::2]):
        phrase = voiced & (times >= start - 0.02) & (times <= end + 0.02)
        if phrase.sum() > 15:
            level = np.median(semitones[phrase])
            shaped[phrase] = np.clip(level * style["phrase_pitch"], -4, 5) + (semitones[phrase] - level) * style["syllable_pitch"]
    shaped_pitch = np.where(voiced, center * 2 ** (np.clip(shaped, -7, 13) / 12), 0.0)
    result = pyworld.synthesize(shaped_pitch, envelope, aperiodicity, sample_rate, period)[:len(audio)]
    return np.pad(result, (0, len(audio) - len(result)))


def match_loudness(audio, reference, ceiling=0.98, knee=0.8):
    def speech_level(samples):
        active = np.abs(samples) > 0.02 * np.max(np.abs(samples))
        return np.sqrt(np.mean(samples[active].astype(np.float64) ** 2))

    if not np.any(audio) or not np.any(reference):
        return audio
    audio = audio * (speech_level(reference) / speech_level(audio))
    magnitude = np.abs(audio)
    limited = knee + (ceiling - knee) * np.tanh((magnitude - knee) / (ceiling - knee))
    return np.where(magnitude > knee, np.sign(audio) * limited, audio)


def apply_delivery_style(audio, sample_rate, style_id):
    if style_id not in DELIVERY_STYLES:
        raise ValueError("Kiểu đọc không hợp lệ.")
    style = DELIVERY_STYLES[style_id]
    if style is None:
        return audio
    shaped = shape_pitch(shape_pauses(audio, sample_rate, style), sample_rate, style)
    return match_loudness(shaped, audio).astype(np.float32)
