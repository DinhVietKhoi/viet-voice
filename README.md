# Tiếng Việt Studio — bản thử nghiệm

Công cụ đọc tiếng Việt trên máy. Có thể nghe trực tiếp trên trang và lưu WAV. Không có mô hình do dự án tự huấn luyện; chất lượng và khả năng diễn cảm cần được đánh giá bằng nghe thử.

- **Korva**: 10 giọng dựng sẵn, chạy CPU, phù hợp thử nhanh. Chưa có điều khiển thể loại hoặc nhân bản giọng.
- **VoxCPM2**: thử mô tả giọng, cách đọc và giọng tham chiếu; đây là chỉ dẫn thử nghiệm, không bảo đảm giọng vùng miền hoặc cảm xúc chính xác. Chạy CPU rất chậm, GPU phù hợp sẽ hữu ích.

## Chạy trên máy ở nhà

- **Windows:** xem [WINDOWS.md](WINDOWS.md); có sẵn `cai-dat-windows.bat` và `mo-cong-cu-windows.bat`. Chưa kiểm thử các file này trên Windows.
- **Linux:** tạo môi trường Python 3.11, cài PyTorch phù hợp GPU theo hướng dẫn chính thức, sau đó `pip install -r requirements.txt` và chạy `python -m uvicorn backend.app:app --host 127.0.0.1 --port 8765`.
- Đọc [TIEP-TUC-VOI-CODEX.md](TIEP-TUC-VOI-CODEX.md) để tiếp tục nghiên cứu và chuẩn bị huấn luyện trên RTX 3060 Ti.

## Chạy trên macOS

1. Cài [uv](https://docs.astral.sh/uv/getting-started/installation/) và Python 3.11.
2. Mở Terminal trong thư mục này, chạy `./start.command`.
3. Mở http://127.0.0.1:8765. Chọn bộ máy, nhập văn bản và nhấn Tạo giọng đọc. Nghe ngay ở trình phát trên trang; tải WAV là tùy chọn.

Lần đầu cài thư viện và chạy từng bộ máy cần mạng và dung lượng để tải trọng số. VoxCPM2 có trọng số gần 5 GB; tải và tạo trên CPU có thể mất nhiều phút. Ứng dụng chỉ mở trên máy này. Dừng bằng Ctrl+C ở Terminal.

Chỉ sử dụng bản ghi tham chiếu được người sở hữu giọng cho phép. Văn bản dài được chia thành nhiều đoạn nên ngữ điệu và chất giọng có thể không đều.

## Kiểm thử

Đã tạo audio thật với VoxCPM2 và Korva trên CPU; đã kiểm tra trên trình duyệt rằng Korva tạo và phát audio trực tiếp. Đây là thử nghiệm chức năng, không phải đánh giá chất lượng, độ tự nhiên hay khả năng diễn từng thể loại.

## Nguồn và giấy phép

Ứng dụng dùng [KorvaTTS](https://github.com/dogenthq/KorvaTTS) và [VoxCPM2](https://github.com/OpenBMB/VoxCPM), tải trọng số từ Hugging Face. Kiểm tra giấy phép của từng mô hình, thư viện và giọng trước khi phân phối. Mã dự án này chưa chọn giấy phép phát hành.
