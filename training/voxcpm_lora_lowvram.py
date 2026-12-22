from __future__ import annotations

import argparse
import runpy
import sys
from pathlib import Path

import torch


def frozen_linear_weights_to_bf16(model):
    converted = 0
    for name, module in model.named_modules():
        if name.startswith("audio_vae") or not isinstance(module, torch.nn.Linear):
            continue
        for parameter_name in ("weight", "bias"):
            parameter = getattr(module, parameter_name, None)
            if parameter is not None and not parameter.requires_grad and parameter.dtype == torch.float32:
                parameter.data = parameter.data.to(torch.bfloat16)
                converted += parameter.numel()
    return converted


def enable_gradient_checkpointing():
    from torch.utils.checkpoint import checkpoint
    from voxcpm.modules.minicpm4.model import MiniCPMDecoderLayer

    original_forward = MiniCPMDecoderLayer.forward

    def forward(self, hidden_states, position_emb, is_causal):
        if self.training and torch.is_grad_enabled():
            return checkpoint(original_forward, self, hidden_states, position_emb, is_causal, use_reentrant=False)
        return original_forward(self, hidden_states, position_emb, is_causal)

    MiniCPMDecoderLayer.forward = forward


def main():
    parser = argparse.ArgumentParser(description="Chạy train LoRA VoxCPM2 upstream với weights đóng băng ở bf16 để vừa GPU 8 GB.")
    parser.add_argument("--voxcpm-src", type=Path, required=True)
    parser.add_argument("--config_path", required=True)
    parser.add_argument("--no-gradient-checkpointing", action="store_true")
    arguments = parser.parse_args()
    sys.path.insert(0, str(arguments.voxcpm_src / "src"))
    from voxcpm.model.voxcpm2 import VoxCPM2Model

    original_from_local = VoxCPM2Model.from_local.__func__

    def from_local(cls, *args, **kwargs):
        model = original_from_local(cls, *args, **kwargs)
        if kwargs.get("training"):
            converted = frozen_linear_weights_to_bf16(model)
            print(f"Đổi {converted / 1e9:.2f} tỉ tham số đóng băng sang bf16", file=sys.stderr, flush=True)
        return model

    VoxCPM2Model.from_local = classmethod(from_local)
    if not arguments.no_gradient_checkpointing:
        enable_gradient_checkpointing()
    script = arguments.voxcpm_src / "scripts" / "train_voxcpm_finetune.py"
    sys.argv = [str(script), "--config_path", arguments.config_path]
    runpy.run_path(str(script), run_name="__main__")


if __name__ == "__main__":
    main()
