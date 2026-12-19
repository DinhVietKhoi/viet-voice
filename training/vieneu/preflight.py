import argparse
import json
import sys
import time
from pathlib import Path

import torch
from huggingface_hub import snapshot_download


def main():
    parser = argparse.ArgumentParser(description="Check real CUDA model loading and LoRA attachment, without starting training.")
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "preflight.json")
    parser.add_argument("--revision", default="b5daee790bf7f94da74232259b4d8388dd2b80a7")
    args = parser.parse_args()
    sys.path.insert(0, str(args.upstream.resolve() / "src"))
    sys.path.insert(0, str(args.upstream.resolve() / "finetune"))
    from vieneu._v3_turbo_engine.hub_load_v3_turbo import load_v3_turbo_checkpoint
    from vieneu_lora import attach_lora

    if not torch.cuda.is_available():
        raise SystemExit("CUDA unavailable; training has not been started.")
    started = time.monotonic()
    torch.cuda.reset_peak_memory_stats()
    model_id = "pnnbao-ump/VieNeu-TTS-v3-Turbo"
    snapshot_directory = snapshot_download(model_id, revision=args.revision, allow_patterns=["update/*", "README.md", "LICENSE*"])
    model = load_v3_turbo_checkpoint(snapshot_directory, subfolder="update", device=torch.device("cuda"), dtype=torch.float32)
    model.config.use_cache = False
    for parameter in model.parameters():
        parameter.requires_grad_(False)
    model.semantic_backbone.gradient_checkpointing_enable()
    adapter_model = attach_lora(model, r=16, alpha=32, dropout=0.05, target="backbone", unfreeze=[])
    assert adapter_model is not None and model.get_input_embeddings() is model.text_embeddings
    result = {
        "stage": "model_and_lora_loaded_not_training", "optimizer_steps": 0,
        "model_id": model_id, "model_revision": args.revision,
        "gpu": torch.cuda.get_device_name(0), "torch": torch.__version__,
        "bf16_supported": torch.cuda.is_bf16_supported(),
        "trainable_parameters": sum(parameter.numel() for parameter in model.parameters() if parameter.requires_grad),
        "peak_allocated_gib": torch.cuda.max_memory_allocated() / 1024**3,
        "elapsed_seconds": time.monotonic() - started,
        "limitation": "No training batch, optimizer step, or quality evaluation was run by this preflight.",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
    print(f"Snapshot on this machine: {snapshot_directory}")


if __name__ == "__main__":
    main()
