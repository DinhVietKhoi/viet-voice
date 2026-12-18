# Chuẩn bị fine-tune VoxCPM2 bằng LoRA

**Chưa có dữ liệu được thu thập và chưa chạy training.** Đây là quy trình chuẩn bị và cấu hình mẫu, không phải mô hình đã được huấn luyện hay cam kết chất lượng. LoRA vẫn dựa trên trọng số VoxCPM2. Mô hình cần được nghe và đánh giá sau huấn luyện.

Nguồn chính thức: [hướng dẫn fine-tune VoxCPM](https://voxcpm.readthedocs.io/en/latest/finetuning/finetune.html), [mã nguồn VoxCPM](https://github.com/OpenBMB/VoxCPM), [trọng số VoxCPM2](https://huggingface.co/openbmb/VoxCPM2). Ghi lại commit mã nguồn và revision trọng số cụ thể cho mỗi lần chạy; các phiên bản upstream có thể thay đổi.

## Dữ liệu và quyền

Chỉ dùng bản ghi mà người nói đã đồng ý rõ ràng cho mục đích huấn luyện, phát hành và phạm vi sử dụng mong muốn; đồng thời có quyền đối với nội dung đọc và bản ghi. Ghi bằng chứng quyền riêng và lưu an toàn; trường `rights` bên dưới là lời khai, script không thể xác minh quyền. Không đưa dữ liệu cá nhân, bản ghi hoặc bằng chứng đồng ý lên GitHub nếu chưa có quyền chia sẻ.

Thu từng clip sạch, một người nói, WAV PCM mono (không nhạc nền), kèm transcript chính xác. Upstream khuyến nghị 3–30 giây; script chấp nhận 1–30 giây để kiểm tra, nhưng những clip rất ngắn có thể kém ổn định. Upstream tự resample; config VoxCPM2 dùng 16 kHz cho encoder, đầu ra 48 kHz. Nên nghe kiểm tra nhiễu, ngắt và văn bản; script không kiểm chứng nội dung đã đọc, mức nhiễu hoặc cảm xúc.

Tạo JSONL UTF-8, một dòng cho mỗi clip; đường dẫn tương đối tính từ thư mục JSONL:

```jsonl
{"audio":"audio/001.wav","text":"Xin chào mọi người.","speaker_id":"nguoi_01","session_id":"buoi_01","source":"Tự thu ngày 01", "rights":"Đã có văn bản đồng ý cho training và phát hành"}
{"audio":"audio/002.wav","text":"Hôm nay trời rất đẹp.","speaker_id":"nguoi_01","session_id":"buoi_02","source":"Tự thu ngày 02", "rights":"Đã có văn bản đồng ý cho training và phát hành"}
```

Dùng ít nhất hai buổi thu độc lập, gán cùng `session_id` cho các clip trong cùng một buổi. Nên tách các câu/truyện liên quan theo buổi, không chỉ cắt cùng một bản ghi sang cả hai tập. Nhiều giọng cần kiểm tra thủ công rằng tập huấn luyện và đánh giá có thành phần giọng phù hợp; phép chia theo buổi không bảo đảm cân bằng giọng/phong cách. Chuẩn bị thêm tập kiểm tra cuối cùng độc lập, không dùng để điều chỉnh mô hình.

```sh
python training/prepare.py --input /path/to/source.jsonl --out /path/to/prepared --seed 42
```

Script chuẩn hóa Unicode và khoảng trắng trong transcript, kiểm tra WAV, loại dữ liệu trùng bằng cách báo lỗi, tách theo cặp người nói/buổi thu có seed cố định. Nó tạo `train.jsonl` và `val.jsonl` theo định dạng upstream, `provenance.jsonl` ghi nguồn/quyền/split và `summary.json`. Dùng đường dẫn tuyệt đối trong manifest; khi chuyển máy cần chạy lại hoặc sửa đường dẫn. Lưu nguyên bộ chia để các lần thử dùng cùng tập kiểm tra; thêm/bớt nhóm có thể làm kết quả chia thay đổi. Không có `ref_audio` tự sinh; nếu cần đào tạo khả năng tham chiếu, thực hiện theo hướng dẫn upstream và chỉ dùng clip cùng người, tránh rò rỉ tập đánh giá.

## Chạy trên máy NVIDIA

Upstream khuyến nghị Python 3.10–3.11, PyTorch 2.5+, CUDA 12+; ước tính LoRA VoxCPM2 khoảng 20 GB VRAM với batch 16 và max_batch_tokens 8192, thực tế thay đổi theo độ dài clip và cấu hình. Cần dung lượng cho trọng số, dữ liệu và checkpoint; nếu thuê GPU sẽ có chi phí. RTX 3060 Ti 8 GB của bạn thấp hơn mức ước tính này: **chưa xác nhận có thể train VoxCPM2 LoRA trên 8 GB**, kể cả khi giảm batch và số token; có thể hết VRAM. Cần thử nghiệm thực tế hoặc dùng GPU có VRAM lớn hơn. Không có mức phần cứng hoặc dữ liệu nào bảo đảm giọng giống người.

1. Trên máy có GPU NVIDIA, cài môi trường và phụ thuộc training theo [hướng dẫn upstream](https://voxcpm.readthedocs.io/en/latest/finetuning/finetune.html). Clone repo chính thức, chọn và ghi commit; tải trọng số VoxCPM2 về đường dẫn cục bộ theo upstream.
2. Sao chép `voxcpm2_lora.example.yaml`, thay **toàn bộ** đường dẫn `pretrained_path`, `train_manifest`, `val_manifest`, `save_path`, `tensorboard` bằng đường dẫn thật. Các thông số là ví dụ upstream, không phải cấu hình tối ưu; chỉnh batch/token nếu thiếu bộ nhớ.
3. Từ thư mục repo VoxCPM đã clone, chạy:

```sh
python scripts/train_voxcpm_finetune.py --config_path /absolute/path/to/your_lora.yaml
```

Theo dõi loss, nghe audio validation và so sánh nhiều checkpoint trên câu chưa thấy. Loss thấp không bảo đảm giọng tự nhiên. Upstream tự tiếp tục từ `latest` nếu có; dùng thư mục checkpoint mới cho lần thử độc lập. Để dùng LoRA sau khi tạo, upstream hỗ trợ `VoxCPM.from_pretrained("openbmb/VoxCPM2", lora_weights_path="/path/to/checkpoint")`; ứng dụng hiện tại chưa tích hợp lựa chọn checkpoint này.
