#!/usr/bin/env python3
"""Kiểm tra GPU NVIDIA và PyTorch, không thay đổi cấu hình máy."""
import platform
import subprocess
import sys


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            try:
                stream.reconfigure(encoding='utf-8', errors='replace')
            except (OSError, ValueError):
                pass
    print('KIỂM TRA MÁY ĐỂ THỬ HUẤN LUYỆN')
    print(f'Hệ điều hành: {platform.platform()}')
    print(f'Python: {platform.python_version()} ({sys.executable})')
    print('\n1. Driver và GPU NVIDIA')
    try:
        result = subprocess.run(
            ['nvidia-smi', '--query-gpu=index,name,memory.total,driver_version',
             '--format=csv,noheader'], capture_output=True, text=True,
            encoding='utf-8', errors='replace', timeout=15, check=False,
        )
        if result.returncode == 0 and result.stdout.strip():
            for line in result.stdout.strip().splitlines():
                print('  GPU, tên, VRAM tổng, driver: ' + line)
        else:
            print('  Không đọc được thông tin NVIDIA: ' + (result.stderr.strip() or 'lệnh trả về lỗi.'))
    except FileNotFoundError:
        print('  Không tìm thấy nvidia-smi. Có thể máy không có GPU NVIDIA hoặc driver chưa được cài/nhận.')
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f'  Không kiểm tra được nvidia-smi: {exc}')

    print('\n2. PyTorch và CUDA')
    try:
        import torch
    except ImportError:
        print('  Chưa cài PyTorch trong Python này. Chưa thể kiểm tra CUDA qua PyTorch.')
        print('  Lưu ý: GPU xuất hiện trong nvidia-smi vẫn cần bản PyTorch hỗ trợ CUDA.')
        return
    except Exception as exc:
        print(f'  Không tải được PyTorch: {type(exc).__name__}: {exc}')
        return

    print(f'  PyTorch: {torch.__version__}')
    print(f'  CUDA dùng để build PyTorch: {torch.version.cuda or "không có (có thể là bản CPU)"}')
    try:
        available = torch.cuda.is_available()
        print(f'  PyTorch nhận CUDA: {"Có" if available else "Không"}')
        if not available:
            print('  Chưa thể huấn luyện bằng CUDA trong môi trường Python này. Kiểm tra driver và bản PyTorch.')
            return
        for index in range(torch.cuda.device_count()):
            props = torch.cuda.get_device_properties(index)
            print(f'  GPU {index}: {props.name}')
            print(f'    VRAM tổng: {props.total_memory / 1024**3:.2f} GiB')
            print(f'    Compute capability: {props.major}.{props.minor}')
            try:
                free, total = torch.cuda.mem_get_info(index)
                print(f'    VRAM đang trống: {free / 1024**3:.2f} / {total / 1024**3:.2f} GiB')
            except (AttributeError, RuntimeError):
                print('    Không đọc được VRAM đang trống.')
    except Exception as exc:
        print(f'  Lỗi khi kiểm tra CUDA: {type(exc).__name__}: {exc}')
        return
    print('\nGPU được nhận không đảm bảo mô hình cụ thể sẽ vừa VRAM; cần chạy thử cấu hình training thực tế.')


if __name__ == '__main__':
    main()
