#!/usr/bin/env python3
"""Generate a listening set from the local Viet Voice API; no automatic scoring."""
from __future__ import annotations
import argparse
import csv
import datetime as dt
import json
from pathlib import Path
import re
import time
import urllib.error
import urllib.request
import uuid

HERE = Path(__file__).resolve().parent


def multipart(fields: dict[str, str]):
    boundary = "vietvoice-" + uuid.uuid4().hex
    parts = []
    for name, value in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8765", help="Địa chỉ server local")
    parser.add_argument("--engine", choices=["korva", "voxcpm"], default="korva")
    parser.add_argument("--voices", nargs="+", default=None, help="Tên giọng Korva; mặc định toàn bộ 10 giọng")
    parser.add_argument("--description", default="", help="Mô tả cho VoxCPM, bỏ trống cho Korva")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--steps", type=int, default=10)
    parser.add_argument("--out", type=Path, required=True, help="Thư mục kết quả mới hoặc trống")
    parser.add_argument("--cases", type=Path, default=HERE / "cases.json")
    args = parser.parse_args()
    if args.engine == "korva" and args.description:
        parser.error("Korva không hỗ trợ mô tả giọng")
    if not 0 <= args.seed <= 2**32-1 or not 1 <= args.steps <= 50:
        parser.error("Seed hoặc số bước không hợp lệ")
    voices = args.voices or (["bao_kim", "khanh_vy", "ngoc_huyen", "phuong_linh", "quynh_nhu", "gia_bao", "hoang_nam", "huu_dat", "quang_huy", "thanh_phong"] if args.engine == "korva" else ["default"])
    if args.engine == "voxcpm" and voices != ["default"]:
        parser.error("VoxCPM dùng --description, không dùng --voices")
    if any(not re.fullmatch(r"[a-z0-9_]+", voice) for voice in voices):
        parser.error("Tên giọng không hợp lệ")
    cases = json.loads(args.cases.read_text(encoding="utf-8"))
    if not isinstance(cases, list) or not cases:
        parser.error("Bộ câu thử phải là danh sách không rỗng")
    if any(not isinstance(case, dict) or not re.fullmatch(r"[a-z0-9_]+", str(case.get("id", ""))) or not case.get("text") or not case.get("category") for case in cases):
        parser.error("Bộ câu thử cần id, category và text hợp lệ")
    if len({case["id"] for case in cases}) != len(cases):
        parser.error("ID câu thử phải duy nhất")
    if args.out.exists() and any(args.out.iterdir()):
        parser.error("Thư mục kết quả phải trống để tránh ghi đè")
    args.out.mkdir(parents=True, exist_ok=True)
    rows = []
    for voice in voices:
        for case in cases:
            name = f'{voice}__{case["id"]}.wav'
            fields = {"engine": args.engine, "voice_id": voice, "text": case["text"], "voice_description": args.description, "seed": str(args.seed), "steps": str(args.steps)}
            body, content_type = multipart(fields)
            req = urllib.request.Request(args.url.rstrip("/") + "/api/generate", data=body, headers={"Content-Type": content_type}, method="POST")
            started = time.monotonic()
            status, error = "ok", ""
            try:
                with urllib.request.urlopen(req, timeout=1800) as response:
                    data = response.read()
                    if not data.startswith(b"RIFF") or data[8:12] != b"WAVE":
                        raise ValueError("API không trả về WAV hợp lệ")
                    (args.out / name).write_bytes(data)
            except (OSError, ValueError, urllib.error.HTTPError) as exc:
                status, error, name = "error", str(exc), ""
            elapsed = round(time.monotonic() - started, 2)
            rows.append({"voice": voice, "case_id": case["id"], "category": case["category"], "text": case["text"], "file": name, "status": status, "seconds": elapsed, "error": error, "naturalness": "", "pronunciation": "", "emotion": "", "notes": ""})
            print(f'{voice} / {case["id"]}: {status} ({elapsed}s)', flush=True)
    with (args.out / "scores.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    metadata = {"created_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "engine": args.engine, "voices": voices, "description": args.description, "seed": args.seed, "steps": args.steps if args.engine == "voxcpm" else 32, "cases": len(cases), "results": len(rows), "successful": sum(row["status"] == "ok" for row in rows), "api_url": args.url}
    (args.out / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if any(row["status"] == "error" for row in rows):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
