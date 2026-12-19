# Pipeline LoRA riêng — chưa thay thế Hữu Đạt

App mặc định dùng KorvaTTS Hữu Đạt. Pipeline này thử **VieNeu v3 Turbo**, là mô hình khác. Chỉ đưa model mới vào dùng sau khi nghe đối chiếu tốt hơn; không gọi nó là Hữu Đạt đã fine-tune.

## Đã xác minh trên máy ngày 19/12/2026

- CUDA thật: RTX 3060 Ti 8 GB, PyTorch 2.8.0+cu128, transformers 4.57.6, PEFT 0.14.0, accelerate 1.16.0.
- Test kỹ thuật: 3 optimizer steps trên codec của một preset Thái Sơn, 3,92 giây; cập nhật 84 tensor LoRA B và lưu adapter 12,8 MB. Log tóm tắt: `smoke-result.json`, `smoke-metrics.json`.
- Bản chép ASR tạm thời chưa được xác minh bằng nghe; không có validation hoặc chứng minh giọng tự nhiên hơn. Không dùng adapter này làm model phát hành.
- `upstream.patch` sửa thiếu `get_input_embeddings` gây lỗi PEFT khi bật gradient checkpointing, và thêm `--eval-data` để giữ validation độc lập theo buổi thu.

## Nguồn đã khóa

- Code: https://github.com/pnnbao97/VieNeu-TTS , commit `e5013a1cadc2c754e292edc89bc7da0abfb42c96`.
- Model: https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo , revision `b5daee790bf7f94da74232259b4d8388dd2b80a7`.
- Tác giả công bố Apache-2.0 cho model và preset, kèm xác nhận quyền/đồng ý cho preset trong mục Usage Rights & Licensing FAQ của model card. Đây là xác nhận của nhà phát hành, không phải kiểm tra độc lập các văn bản riêng.
- Common Voice tiếng Việt 28.0 bị loại cho LoRA một giọng: datasheet hiện ghi không dùng để clone/imitate giọng người đóng góp, dù nhãn CC0. Không chỉ dựa nhãn license để bỏ qua điều kiện đi kèm.

## Chuẩn bị môi trường riêng

Clone upstream tới thư mục riêng, checkout đúng commit và áp dụng patch từ thư mục upstream:

```sh
git apply /absolute/path/to/viet-voice/training/vieneu/upstream.patch
```

Dùng môi trường CUDA riêng theo upstream; giữ bộ phiên bản đã đo ở trên khi tái hiện test. Không cài đè vào môi trường CPU của app. Tải đầy đủ snapshot model đã khóa, gồm `update/`, ONNX codec và các asset cần cho chuẩn bị dữ liệu. Preflight chỉ tải phần cần để nạp model, không tải đủ mọi asset của pipeline:

```sh
python training/vieneu/preflight.py --upstream /path/to/VieNeu-TTS
```

## Dữ liệu rồi mới train

Trong tab Training của app, nhập manifest JSONL và tệp ghi nhận quyền sử dụng. Script kiểm WAV, trùng audio/văn bản và tách theo buổi thu. Quyền là xác nhận của người chuẩn bị, không được tự sinh hoặc coi kiểm tra định dạng là xác minh quyền. Không track dữ liệu, bằng chứng hoặc checkpoint vào Git.

Pipeline LoRA này yêu cầu một người nói, clip 3–15 giây, ít nhất hai buổi thu độc lập. Chuẩn bị thêm tập nghe cuối cùng chưa dùng để chọn checkpoint. Chạy trong môi trường CUDA đã chuẩn bị:

```sh
python training/run_vieneu.py --prepared /path/from/studio --upstream /path/to/VieNeu-TTS --base /path/to/full/pinned/model/snapshot --output /path/to/new/experiment --max-steps 100
```

Script từ chối ghi đè, kiểm lại hash audio/bằng chứng, chuẩn bị train/validation riêng rồi gọi LoRA batch 1, gradient accumulation 4, checkpointing. Kết quả ở `experiment/adapter` và `experiment/merged`. Không upload tự động. Chưa chạy toàn bộ pipeline này với bộ dữ liệu thật đủ lớn trong phiên này; giới hạn VRAM trên clip dài và chất lượng phải đo trong lượt đó.
