#!/bin/bash
set -e
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"
if ! command -v uv >/dev/null 2>&1; then
  echo 'Cần cài uv: https://docs.astral.sh/uv/getting-started/installation/'
  exit 1
fi
export UV_CACHE_DIR="${UV_CACHE_DIR:-$PWD/.cache/uv}"
export HF_HOME="${HF_HOME:-$PWD/.cache/huggingface}"
export HF_HUB_DISABLE_XET=1
uv venv --allow-existing --python 3.11 .venv
uv pip install --python .venv/bin/python -r requirements.txt
printf '\nMở http://127.0.0.1:8765 trong trình duyệt. Lần đầu tạo giọng cần tải mô hình.\n'
exec .venv/bin/python -m uvicorn backend.app:app --host 127.0.0.1 --port 8765
