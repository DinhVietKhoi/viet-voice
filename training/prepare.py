#!/usr/bin/env python3
"""Validate a consent-documented JSONL dataset and create fixed held-out manifests."""
import argparse
import hashlib
import json
import random
import unicodedata
import wave
from pathlib import Path


def fail(message):
    raise SystemExit(message)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input', type=Path, required=True, help='JSONL source manifest')
    p.add_argument('--out', type=Path, required=True, help='New or empty output directory')
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--val-fraction', type=float, default=0.2)
    a = p.parse_args()
    if not 0 < a.val_fraction < 1:
        fail('val-fraction phải nằm giữa 0 và 1')
    if a.out.exists() and (not a.out.is_dir() or any(a.out.iterdir())):
        fail('Thư mục đầu ra phải mới hoặc rỗng')
    required = ('audio', 'text', 'speaker_id', 'session_id', 'source', 'rights')
    samples, groups, hashes, texts = [], {}, set(), set()
    for line_number, line in enumerate(a.input.read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
            if not isinstance(item, dict) or any(not isinstance(item.get(k), str) or not item[k].strip() for k in required):
                raise ValueError('cần audio, text, speaker_id, session_id, source, rights (chuỗi không rỗng)')
            text = ' '.join(unicodedata.normalize('NFC', item['text']).split())
            if len(text) < 2:
                raise ValueError('text quá ngắn')
            audio = Path(item['audio']).expanduser()
            if not audio.is_absolute():
                audio = a.input.resolve().parent / audio
            audio = audio.resolve(strict=True)
            with wave.open(str(audio), 'rb') as wav:
                frames, rate, channels = wav.getnframes(), wav.getframerate(), wav.getnchannels()
                if wav.getcomptype() != 'NONE' or channels != 1 or rate <= 0 or frames <= 0:
                    raise ValueError('cần WAV PCM mono có âm thanh')
                duration = frames / rate
                if not 1 <= duration <= 30:
                    raise ValueError('clip phải dài 1–30 giây; khuyến nghị 3–30 giây')
                digest = hashlib.sha256(wav.readframes(frames)).hexdigest()
            if digest in hashes:
                raise ValueError('âm thanh trùng với mẫu trước')
            if text.casefold() in texts:
                raise ValueError('văn bản trùng với mẫu trước; cần loại trùng để tránh rò rỉ tập kiểm tra')
            hashes.add(digest)
            texts.add(text.casefold())
            group = (item['speaker_id'].strip(), item['session_id'].strip())
            groups.setdefault(group, []).append(len(samples))
            samples.append({'audio': str(audio), 'text': text, 'duration': round(duration, 4),
                            'speaker_id': group[0], 'session_id': group[1],
                            'source': item['source'].strip(), 'rights': item['rights'].strip(), 'sha256_pcm': digest})
        except (ValueError, OSError, EOFError, wave.Error, json.JSONDecodeError) as exc:
            fail(f'Dòng {line_number}: {exc}')
    if len(groups) < 2:
        fail('Cần ít nhất hai nhóm speaker_id/session_id để tách tập kiểm tra theo buổi thu.')
    ordered_groups = sorted(groups)
    random.Random(a.seed).shuffle(ordered_groups)
    val_count = max(1, min(len(ordered_groups) - 1, round(len(ordered_groups) * a.val_fraction)))
    val_groups = set(ordered_groups[:val_count])
    a.out.mkdir(parents=True, exist_ok=True)
    manifests = {'train': [], 'val': []}
    provenance = []
    for sample in samples:
        split = 'val' if (sample['speaker_id'], sample['session_id']) in val_groups else 'train'
        manifests[split].append({key: sample[key] for key in ('audio', 'text', 'duration')})
        provenance.append(dict(sample, split=split))
    for split, rows in manifests.items():
        (a.out / f'{split}.jsonl').write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8')
    (a.out / 'provenance.jsonl').write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in provenance), encoding='utf-8')
    summary = {'seed': a.seed, 'val_fraction_requested': a.val_fraction, 'input': str(a.input.resolve()),
               'train_samples': len(manifests['train']), 'val_samples': len(manifests['val']),
               'groups': len(groups), 'note': 'Source and rights are user statements, not independently verified.'}
    (a.out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
