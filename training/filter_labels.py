from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

LICENSE = "CC BY 3.0 (YODAS2, espnet/yodas2)"


def keep(label, min_logprob, chars_per_second):
    text = label.get("text", "").strip()
    if not text or label.get("logprob", -9) < min_logprob:
        return False
    rate = len(text) / max(label["duration"], 1e-3)
    return chars_per_second[0] <= rate <= chars_per_second[1]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Lọc lời chép máy và cân số đoạn mỗi video trước khi train.")
    parser.add_argument("--data", type=Path, default=Path("local-data/train"))
    parser.add_argument("--min-logprob", type=float, default=-0.5)
    parser.add_argument("--min-chars-per-second", type=float, default=8)
    parser.add_argument("--max-chars-per-second", type=float, default=22)
    parser.add_argument("--max-per-video", type=int, default=60)
    parser.add_argument("--seed", type=int, default=42)
    arguments = parser.parse_args()
    labels = [json.loads(line) for line in (arguments.data / "labels.jsonl").read_text(encoding="utf-8").splitlines()
              if line.strip()]
    limits = (arguments.min_chars_per_second, arguments.max_chars_per_second)
    by_video = defaultdict(list)
    for label in labels:
        if keep(label, arguments.min_logprob, limits):
            by_video[label["source"]].append(label)
    generator = random.Random(arguments.seed)
    rows = []
    for video_id in sorted(by_video):
        chosen = by_video[video_id]
        generator.shuffle(chosen)
        for label in sorted(chosen[:arguments.max_per_video], key=lambda item: item["audio"]):
            rows.append({"audio": f"clips/{label['audio']}", "text": label["text"].strip(), "speaker_id": video_id,
                         "session_id": video_id, "source": f"youtube:{video_id} {label['style']}",
                         "rights": LICENSE, "style": label["style"]})
    output = arguments.data / "filtered.jsonl"
    output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    total = Counter(label["source"] for label in labels)
    kept = Counter(row["speaker_id"] for row in rows)
    for video_id in sorted(total):
        print(f"{video_id}: giữ {kept[video_id]}/{total[video_id]}")
    print(f"Tổng giữ {len(rows)}/{len(labels)} -> {output}")
    print("Theo kiểu:", dict(Counter(row["style"] for row in rows)))


if __name__ == "__main__":
    main()
