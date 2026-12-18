#!/usr/bin/env python3
"""Compare reference transcripts against human and synthetic speech using ASR.

WER is a proxy for recognizability, not a naturalness, quality or accent score.
"""
import argparse
import json
import re
import unicodedata
from pathlib import Path


def normalize(text):
    text = unicodedata.normalize('NFC', text).lower()
    text = ''.join(char if unicodedata.category(char)[0] not in ('P', 'S') else ' ' for char in text)
    return re.sub(r'\s+', ' ', text).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pairs', type=Path, default=Path(__file__).parent / 'so-sanh' / 'noi-dung.json')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--model', default='small', help='Model name or local model directory for faster-whisper')
    parser.add_argument('--device', default='cpu')
    args = parser.parse_args()
    from faster_whisper import WhisperModel
    from jiwer import wer
    pairs = json.loads(args.pairs.read_text(encoding='utf-8'))
    model = WhisperModel(args.model, device=args.device, compute_type='int8' if args.device == 'cpu' else 'float16')
    result = []
    for pair in pairs:
        record = {'id': pair['id'], 'reference': pair['text']}
        for kind in ('human', 'ai'):
            audio = args.pairs.parent / pair[kind]
            segments, _ = model.transcribe(str(audio), language='vi', beam_size=5, vad_filter=False)
            transcript = ' '.join(segment.text.strip() for segment in segments).strip()
            truth = normalize(pair['text'])
            record[kind] = {'file': pair[kind], 'asr': transcript, 'wer': round(wer(truth, normalize(transcript)), 3)}
        result.append(record)
        print(json.dumps(record, ensure_ascii=False), flush=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({'model': args.model, 'language': 'vi', 'warning': 'ASR sai được; WER không đo độ tự nhiên hay cảm xúc.', 'results': result}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
