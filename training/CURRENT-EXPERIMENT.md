# Thử nghiệm hiện tại: 22/12/2026

## Trạng thái 22/12 tối (máy Windows RTX 3060 Ti 8 GB)

Đã chạy được trọn vòng trên GPU 8 GB:
- Môi trường `.venv-train/` (Python 3.11, torch 2.8.0+cu128, voxcpm 2.0.3, faster-whisper). Trên Windows phải thêm `.venv-train/Lib/site-packages/torch/lib` vào `PATH` (Whisper cần `cublas64_12.dll`). `huggingface_hub` bị treo khi tải trên máy này nên tải bằng curl vào `local-data/VoxCPM2/` và `local-data/whisper-turbo/`. Mã upstream ở `local-data/voxcpm-src/`, tag 2.0.3.
- Dataset: đủ 668 đoạn có lời chép. `training/filter_labels.py` lọc theo logprob ≥ -0.5, 8-22 ký tự/giây, tối đa 60 đoạn mỗi video, còn 361 đoạn (tin tức 236, kể chuyện 65, truyện ma 60). `prepare.py` chia theo video: train 323, val 38. Vẫn lệch, truyện ma và kể chuyện gần như chỉ có một người mỗi loại.
- Đọc thử VoxCPM2 gốc bằng tiếng Việt: VRAM đỉnh 5,3 GB, khoảng 1,3-1,6 giây chạy cho 1 giây audio, `optimize=False`. Mẫu ở `local-data/smoke/base_*.wav`, chưa có người nghe.
- Upstream train LoRA để model ở fp32, cần khoảng 9 GB nên không vừa card. `training/voxcpm_lora_lowvram.py` đổi các Linear đóng băng sang bf16 (1,74 tỉ tham số) và bật gradient checkpointing cho mỗi `MiniCPMDecoderLayer`. Không checkpointing: VRAM tràn khoảng 5,9 GB sang RAM chung, 40 giây mỗi bước. Có checkpointing: khoảng 10 giây mỗi bước (batch 1 × accum 4, `max_batch_tokens` 1024), loss khớp đúng từng số với lượt không checkpointing. VRAM vẫn sát trần 7,9 GB, đôi lúc tràn khoảng 2 GB.
- Train thử 20 bước lưu được checkpoint. Nạp lại để đọc thì phải truyền `LoRAConfig` từ `lora_config.json` (mặc định r=8 sẽ lệch kích thước). Mẫu ở `local-data/smoke/lora20_*.wav`.
- `training/run1.local.yaml` (300 bước, validation mỗi 100 bước, lưu mỗi 25 bước) CHƯA chạy xong. Lượt đầu tới bước 90 (loss/diff train từ 1,03 xuống khoảng 0,91) thì bị dừng vì hết RAM. Tiến trình train chiếm 8,8 GB RAM, commit 20 GB, VRAM tràn khoảng 1,8 GB, máy chỉ có 16 GB. Lượt sau cần giảm RAM trước khi chạy: `max_batch_tokens` nhỏ hơn hoặc bỏ sinh audio lúc validation.

Việc tiếp:
1. Nghe so sánh `base` / `lora20` / run1 trên câu không có trong train. Loss không chứng minh được giọng hay hơn.
2. Giảm VRAM thêm khoảng 1,1 GB: weights gốc trong `LoRALinear` (396 triệu tham số) và embedding (150 triệu) vẫn để fp32, có thể ép nốt sang bf16 vì file gốc lưu sẵn bf16. Chưa thử.
3. Thêm người kể cho truyện ma và kể chuyện, nếu không LoRA sẽ học giọng của một người. Các video có nhạc nền cần tách nhạc trước.

## Làm tiếp từ đây (máy RTX 3060 Ti)

Mục tiêu: đọc đúng chữ, đúng nhịp, kể theo thể loại. Học **cách kể** từ người thật, không bắt chước giọng của ai.

Đã xong:
- Tốc độ mặc định đổi từ 0.94 sang 1.15. Đo 40 câu, giọng Hữu Đạt, cho Whisper chép lại: từ lệch giảm từ 11,3% xuống 4,4%, từ bị nuốt từ 25 xuống 0. Tốc độ được chọn trên chính 40 câu này nên cần đo lại trên câu mới.
- Có luật đọc số, ngày, đơn vị, viết tắt; có kiểu đọc Truyện ma, Kể chuyện, Tin tức; mỗi đoạn đọc nháp tối đa 4 lượt.
- VoxCPM2 chưa train đọc tiếng Việt được (thử 4 đoạn ngắn, bản 8-bit trên Mac). Chưa so sánh nghe.

Làm tiếp:
1. `python training/build_dataset.py`: tải 12 video YODAS2 (CC BY 3.0), cắt đoạn 3-14 giây, chép lời vào `local-data/train/labels.jsonl`. Cần `faster-whisper` và CUDA trong môi trường training riêng; ngắt giữa chừng thì chạy lại sẽ làm tiếp. Lời chép là của máy, phải nghe kiểm trước khi train.
2. Bỏ đoạn `logprob` thấp, lẫn nhạc hoặc nhiều người nói.
3. Chạy VoxCPM2 trên GPU, rồi thử LoRA vài bước với `batch_size: 1` và `max_batch_tokens` nhỏ, đo VRAM. Hướng dẫn upstream ước tính LoRA cần khoảng 20 GB ở batch 16; **chưa biết 8 GB có đủ không**. Lưu ý `voxcpm` 2.0.3 lỗi khi import với PyTorch mới nhất, chạy được với PyTorch 2.8.0 (kiểm trên Mac).
4. Dữ liệu đang rất lệch: chạy ngày 22/12 được 668 đoạn, truyện ma 295/297 đoạn là của một người, kể chuyện 94/101 đoạn là của một người. Các video có nhạc nền chỉ cắt được 0-3 đoạn vì không tìm ra khoảng lặng; muốn dùng thì phải tách nhạc trước. Thêm người hoặc cân bằng số đoạn trước khi train thật, nếu không model sẽ nhái giọng người đó.
5. Kiểu Truyện ma còn đều giọng: người kể chuyên nghiệp có độ lệch cao độ khoảng 5,8-7,3 nửa cung, app hiện 4,25. Thử tăng `phrase_pitch` / `syllable_pitch` và nới giới hạn trong `viet_voice/delivery.py`, chỉ giữ mức chưa làm sai thêm dấu.

## Mốc trước đó: 19/12/2026

Giọng mặc định là Hữu Đạt (KorvaTTS), mẫu `evaluation/long-form/huu_dat.wav` dài 83,24 giây. Mục tiêu: nam trầm ấm, rõ chữ và nhịp kể chuyện ma tự nhiên. Không dùng giảm pitch làm bằng chứng cải thiện mô hình.

## Đã thực hiện

- Lưu cấu hình suy luận ở `config/narration.json`: Hữu Đạt, 32 bước, speed 0.94 (nay là 1.15), khoảng nghỉ giữa chunk 0.4 giây, seed 42. Đây là thông số đã tạo mẫu mặc định, không phải thông số training.
- Đo CPU với 2, 4, 8 luồng, hai lượt tính giờ sau warmup cho mỗi cấu hình. Kết quả thực ở `evaluation/long-form/cpu-benchmark.json`; chỉ chọn nhanh nhất trong các cấu hình đã đo. Không suy từ tốc độ ra chất lượng.
- Chọn 8 luồng: trung vị 5,06 giây cho 15,02 giây audio, so với 5,62 giây ở 4 luồng và 9,16 giây ở 2 luồng. Chưa chứng minh tối ưu tuyệt đối trên mọi độ dài hoặc tải máy.
- Giảm gain đồng đều khi peak vượt 0.98 trước khi ghi PCM, để tránh clipping; không đổi pitch. Mẫu baseline gốc được giữ nguyên để đối chiếu.
- Mẫu kể dài đang là mốc đánh giá và không được đưa vào dữ liệu train. Chưa có điểm nghe mù hoặc audio sau training.

## Training kỹ thuật đã chạy, chưa có bản nâng chất lượng

VieNeu v3 Turbo đã chạy 3 optimizer steps thật trên codec của một preset Thái Sơn (3,92 giây) được tác giả xác nhận quyền, tạo adapter và cập nhật 84 tensor LoRA B. Loss 4,5504 → 4,5344 chỉ trên một mẫu, không có validation; không suy ra chất lượng tăng. Bản chép ASR chưa được người nghe xác minh. Chi tiết ở `vieneu/smoke-result.json`, `vieneu/smoke-metrics.json` và `vieneu/README.md`.

KorvaTTS 0.1.3 đang cung cấp ONNX inference. Upstream vẫn ghi voice cloning và training recipes là kế hoạch: https://github.com/dogenthq/KorvaTTS#roadmap . Không có training runner hoặc checkpoint fine-tune Hữu Đạt trong dự án này.

Chưa có dataset kèm bằng chứng đồng ý được xác nhận cho thí nghiệm. Đề xuất audio Nguyễn Ngọc Ngạn trên mạng chưa phải bằng chứng cho phép đưa bản ghi vào training. Không tải thêm hoặc dùng các bản ghi đó trong thí nghiệm hiện tại. Có thể tham khảo cách kể mà không dùng bản ghi làm tập huấn luyện.

VoxCPM2 là mô hình khác, không phải checkpoint Hữu Đạt; chưa kiểm chứng training vừa GPU 8 GB. Không tự chuyển mô hình rồi gọi kết quả là Hữu Đạt đã fine-tune.

## Điều kiện để mở lượt training thật

1. Có mô hình train được và xác minh phạm vi dùng của code, weights, dữ liệu.
2. Có bản ghi, transcript, nguồn và bằng chứng đồng ý phù hợp; chia train/validation/test độc lập.
3. Chạy forward/backward thật trên RTX 3060 Ti, đo VRAM rồi mới mở lượt ngắn có log và checkpoint.
4. Nghe mù trước/sau trên cùng nội dung held-out, kiểm lỗi đọc và độ ổn định giọng. Chỉ chốt cải thiện sau đánh giá.
