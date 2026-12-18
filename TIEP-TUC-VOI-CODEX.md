# Bàn giao dự án giọng Việt

Mục tiêu của Khôi: công cụ miễn phí, cuối cùng đưa lên GitHub, nhiều giọng Việt và phong cách (đọc báo, kể chuyện, chuyện ma, thuyết minh) tự nhiên như người thật. Không kết luận hoàn thành chỉ vì làm giao diện hoặc tạo được WAV. Người dùng từng thử VieNeu và đánh giá đọc tệ; không lấy VieNeu làm lựa chọn mặc định. Người dùng muốn agent tự làm và tự kiểm thử.

## Tình trạng đã làm

- App local `backend/app.py` và `frontend/`, KorvaTTS 10 giọng sẵn và VoxCPM2 tùy chọn. Korva không hỗ trợ các điều khiển thể loại; VoxCPM2 chỉ dùng mô tả thử nghiệm, không bảo đảm đúng phong cách. Chưa tinh chỉnh hay huấn luyện mô hình nào.
- Đã tạo âm thanh thật bằng cả Korva và VoxCPM2 trên CPU của Mac. Mười giọng Korva đã trả WAV với câu ngắn; trang phát trực tiếp được. Không suy ra chất lượng tự nhiên từ kiểm tra này.
- `evaluation/results-real`: 20 mẫu từ một giọng, 20/20 thành công, chưa có người nghe chấm. `evaluation/so-sanh`: 3 cặp người thật/AI đọc cùng câu, có ghi nguồn; ASR thử nghiệm nằm trong `asr-results.json`, có lỗi nhận dạng và cách viết số, không đo độ tự nhiên. Chưa chứng minh chất lượng.
- `training/DATASET_AUDIT.md` kiểm tra một phần FPT; dữ liệu không có nhãn người đọc/buổi thu nên chưa thể chia theo người đọc hay khẳng định phù hợp train một giọng. `training/MODEL_RESEARCH.md` đối chiếu ứng viên và giới hạn giấy phép.
- `training/prepare.py` kiểm tra manifest và tách train/validation, chưa train thật; `training/README.md` có cấu hình tham khảo VoxCPM2. VoxCPM2 LoRA upstream ước tính ~20 GB VRAM ở cấu hình ví dụ, chưa xác nhận chạy được 8 GB.
- GitHub private chưa được tạo vì chưa xác thực GitHub. Không có trọng số mô hình và không có toàn bộ dataset trong gói này. Ba bản ghi tham chiếu được ghi nguồn trong evaluation/so-sanh/README.md. Không đẩy ghi âm người khác lên repo nếu chưa kiểm tra quyền.

## Máy tiếp theo: NVIDIA RTX 3060 Ti 8 GB

1. Kiểm tra máy, hệ điều hành, dung lượng, Python, driver, CUDA PyTorch bằng `python training/check_gpu.py`. Không tự cho rằng có GPU cho tới khi script phát hiện được CUDA thật.
2. Xác định mô hình và bản code có thể thử fine-tune trong 8 GB, dựa nguồn gốc, giấy phép code/weights/dataset. Qwen3-TTS 0.6B là một ứng viên nghiên cứu vì có hướng dẫn fine-tune một người nói, nhưng model gốc không liệt kê tiếng Việt trong danh sách ngôn ngữ chính thức; khả năng chạy 8 GB và chất lượng tiếng Việt chưa xác minh. Kiểm tra lỗi đã biết trong upstream trước khi áp dụng. Không xem VoxCPM2 là phương án đã vừa 8 GB.
3. Chuẩn bị dữ liệu người Việt thật, transcript khớp, người đọc và nguồn nội dung có quyền sử dụng. Dataset FPT public là ứng viên thử kỹ thuật nhưng cần rà soát nguồn và quyền cụ thể, có thể không phù hợp kể chuyện diễn cảm. Chưa giả định các tệp đã được cấp quyền cho mọi mục đích.
4. Làm một thử nghiệm nhỏ: baseline, held-out, đo VRAM thực tế và train checkpoint. Đánh giá trước/sau trên cùng câu chưa thấy; tạo cặp nghe mù và ghi thông số. Chỉ nói đã train khi có log, checkpoint và kiểm thử thực tế. Khả năng đọc tốt một giọng không có nghĩa đã có đầy đủ các giọng và thể loại.
5. Khi chất lượng được kiểm chứng mới tích hợp checkpoint vào ứng dụng; sau đó tạo GitHub private khi tài khoản đã được xác thực và được yêu cầu. Không đưa dữ liệu cá nhân, weights hoặc tệp lớn lên GitHub mặc định.

Nguồn chính: https://github.com/QwenLM/Qwen3-TTS/tree/main/finetuning ; https://voxcpm.readthedocs.io/en/latest/finetuning/finetune.html ; https://data.mendeley.com/datasets/k9sxg2twv4/4 .
