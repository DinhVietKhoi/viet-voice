# Khả thi fine-tune KorvaTTS

Kiểm tra ngày **19/12/2026**. Chỉ đọc mã, metadata và nguồn chính thức; không tải dataset hoặc chạy training.

**Kết luận:** chưa đủ thành phần công khai để triển khai và xác nhận LoRA Hữu Đạt. Đây là khoảng trống công cụ đã kiểm tra, không phải kết luận Korva không thể fine-tune.

## Bằng chứng

- Môi trường app dùng `korvatts==0.1.3`. Kiểm tra trực tiếp `assets.py`, `session.py`, `tts.py`: tải asset `onnx/*`, `voice_styles/*`; chạy `onnxruntime.InferenceSession`. Bốn graph là duration predictor, text encoder, vector estimator và vocoder. Package không cung cấp optimizer/training loop.
- [GitHub tại commit `5992fd11e6083c998ae4005ba245681a95421a80`](https://github.com/dogenthq/KorvaTTS/tree/5992fd11e6083c998ae4005ba245681a95421a80): README đặt PyTorch training/fine-tuning trong phase 2, trạng thái planned. [Danh sách file đã kiểm tra](https://api.github.com/repos/dogenthq/KorvaTTS/git/trees/5992fd11e6083c998ae4005ba245681a95421a80?recursive=1) không có training loop hay định nghĩa model PyTorch để nạp checkpoint.
- [Model tại revision `e5c8c218e93c1d8daa53bfe0e62b8fbc5a5e991d`](https://huggingface.co/dogenthq/KorvaTTS/tree/e5c8c218e93c1d8daa53bfe0e62b8fbc5a5e991d): [metadata/file inventory](https://huggingface.co/api/models/dogenthq/KorvaTTS/revision/e5c8c218e93c1d8daa53bfe0e62b8fbc5a5e991d) chỉ thấy ONNX, config, style JSON và audio minh họa/tham chiếu; không thấy `.pt`, `.pth`, `.ckpt` hoặc `.safetensors`. Style JSON không phải LoRA adapter. [Model card](https://huggingface.co/dogenthq/KorvaTTS/blob/e5c8c218e93c1d8daa53bfe0e62b8fbc5a5e991d/README.md) mô tả các asset cho inference.
- [MODEL_LICENSE.md đã khóa commit](https://github.com/dogenthq/KorvaTTS/blob/5992fd11e6083c998ae4005ba245681a95421a80/MODEL_LICENSE.md) công bố Apache-2.0 cho weights/style, cho phép fine-tune với điều kiện giấy phép; đồng thời yêu cầu quyền sử dụng giọng phù hợp. Quyền được phép không tự tạo ra recipe kỹ thuật. [NOTICE](https://github.com/dogenthq/KorvaTTS/blob/5992fd11e6083c998ae4005ba245681a95421a80/NOTICE) ghi nguồn thành phần ngoài cần giữ khi phân phối.

## Cần gì tiếp theo?

1. Có model trainable/checkpoint tương thích và recipe upstream, hoặc thực hiện một dự án tái dựng riêng rồi chứng minh khớp baseline. Không giả định chuyển ONNX sang PyTorch là đủ.
2. Xác định loss, target module, đóng băng/tham số cập nhật, dữ liệu đầu vào và cách export trở lại ONNX.
3. Có dữ liệu được phép, transcript được nghe kiểm tra, train/validation tách buổi thu; đo một bước forward/backward và VRAM trước khi lên lịch dài.
4. Nghe đối chiếu mù trên văn bản chưa học, kiểm tra phát âm và ổn định giọng; chỉ tích hợp khi tốt hơn baseline.

Chưa có căn cứ ước lượng thời gian training, VRAM cho clip dài hoặc mức cải thiện. Thử nghiệm VieNeu riêng trong repo không chứng minh khả năng fine-tune Korva.
