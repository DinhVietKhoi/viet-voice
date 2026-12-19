from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import uuid
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Train a separate experimental VieNeu LoRA from a consent-documented, session-split dataset.")
    parser.add_argument("--prepared", type=Path, required=True, help="Directory produced by the Studio dataset preparation")
    parser.add_argument("--upstream", type=Path, required=True, help="VieNeu checkout with training/vieneu/upstream.patch applied")
    parser.add_argument("--base", type=Path, required=True, help="Pinned model snapshot containing update/ weights and tokenizers")
    parser.add_argument("--output", type=Path, required=True, help="New output directory, outside the repository's tracked files")
    parser.add_argument("--max-steps", type=int, default=100)
    args = parser.parse_args()
    if not 1 <= args.max_steps <= 10000:
        parser.error("max-steps must be 1..10000")
    if args.output.exists():
        parser.error("Output directory must not already exist; checkpoints are never overwritten.")
    consent = json.loads((args.prepared / "consent-record.local.json").read_text(encoding="utf-8"))
    consent_path = Path(consent["path"])
    if not consent.get("user_attested_rights") or hashlib.sha256(consent_path.read_bytes()).hexdigest() != consent["sha256"]:
        parser.error("Consent record missing or changed; prepare the dataset again.")
    provenance_rows = [json.loads(line) for line in (args.prepared / "provenance.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    speaker_ids = sorted({row["speaker_id"] for row in provenance_rows})
    if len(speaker_ids) != 1:
        parser.error("This LoRA pipeline requires exactly one speaker.")
    if any(not 3 <= row["duration"] <= 15 for row in provenance_rows):
        parser.error("Every clip must be 3–15 seconds for this pipeline. Split long clips and prepare again.")
    if not all(any(row["split"] == split for row in provenance_rows) for split in ("train", "val")):
        parser.error("Both train and independent validation are required.")
    training_script = args.upstream / "finetune/train_lora.py"
    if "--eval-data" not in training_script.read_text(encoding="utf-8"):
        parser.error("Apply training/vieneu/upstream.patch before training; independent validation support is required.")
    args.output.mkdir(parents=True)
    audio_directory = args.output / "dataset/raw_audio"
    audio_directory.mkdir(parents=True)
    split_metadata = {"train": [], "val": []}
    for row in provenance_rows:
        source_audio = Path(row["audio"])
        import wave

        with wave.open(str(source_audio), "rb") as audio:
            current_digest = hashlib.sha256(audio.readframes(audio.getnframes())).hexdigest()
        if current_digest != row["sha256_pcm"]:
            raise ValueError(f"Audio changed since preparation: {source_audio.name}")
        audio_name = uuid.uuid4().hex + ".wav"
        shutil.copy2(source_audio, audio_directory / audio_name)
        split_metadata[row["split"]].append(f"{audio_name}|{row['text'].replace('|', ' ')}")
    (args.output / "run.json").write_text(json.dumps({
        "model_directory": str(args.base.resolve()), "speaker_id": speaker_ids[0],
        "max_steps": args.max_steps, "quality_improvement_proven": False,
        "train_rows": len(split_metadata["train"]), "validation_rows": len(split_metadata["val"]),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    for split, metadata_lines in split_metadata.items():
        metadata_path = args.output / f"{split}-metadata.csv"
        metadata_path.write_text("\n".join(metadata_lines) + "\n", encoding="utf-8")
        subprocess.run([
            sys.executable, str(args.upstream / "finetune/prepare_dataset.py"),
            "--metadata", str(metadata_path.resolve()), "--audio-dir", str(audio_directory.resolve()),
            "--out", str((args.output / f"{split}.parquet").resolve()), "--base", str(args.base.resolve()),
        ], check=True)
    subprocess.run([
        sys.executable, str(training_script), "--data", str((args.output / "train.parquet").resolve()),
        "--eval-data", str((args.output / "val.parquet").resolve()),
        "--base", str(args.base.resolve()), "--subfolder", "update", "--run", "experiment",
        "--output-dir", str(args.output.resolve()), "--batch-size", "1", "--grad-accum", "4",
        "--grad-checkpoint", "--num-workers", "0", "--max-length", "1024",
        "--max-steps", str(args.max_steps), "--log-every", "1", "--eval-every", "25",
        "--save-every", "50", "--seed", "42", "--merge",
    ], check=True)
    print("Training finished. Evaluate held-out speech before enabling or publishing this model.")


if __name__ == "__main__":
    main()
