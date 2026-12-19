# Viet Voice — Tiếng Việt Studio

[English](README.en.md) · [Cài trên Windows](WINDOWS.md) · [Đóng góp](CONTRIBUTING.md)

Công cụ chuyển văn bản tiếng Việt thành giọng đọc, chạy trên máy của bạn. Bản mặc định dùng **KorvaTTS trên CPU**, có 10 giọng dựng sẵn và chọn **Hữu Đạt** khi mở lần đầu. Không cần GPU hoặc PyTorch để tạo audio.

![Giao diện Viet Voice Studio](docs/studio.jpg)

## Làm được gì?

- Đọc bài dài tới **20.000 ký tự**, chia đoạn và hiện tiến độ thực tế.
- Tạo audio trong nền; hủy sau đoạn đang xử lý, mở lại trang để xem tiếp.
- Nghe trực tiếp, lưu thư viện trên máy và tải **WAV/TXT**.
- Điều chỉnh tốc độ, khoảng nghỉ; giữ kết quả đã hoàn tất sau khi khởi động lại.
- Trang `/studio` kiểm tra phần cứng, xem trạng thái thử nghiệm và chuẩn bị dataset.

[Nghe mẫu Hữu Đạt](evaluation/long-form/huu_dat.wav) · [Văn bản mẫu](evaluation/long-form/text.txt)

Mẫu dùng model có sẵn, **không phải kết quả fine-tune của dự án**. Chất lượng ngữ điệu, tên riêng và cách ngắt câu còn tùy văn bản; nên nghe thử trước khi dùng cho nội dung dài.

## Chạy nhanh

Cần Python **3.11 hoặc 3.12 64-bit** và mạng để cài thư viện, tải model lần đầu. Trọng số không nằm trong repo. Nội dung nhập và audio được xử lý tại máy, không gửi đến dịch vụ TTS bên ngoài.

### Windows

1. Tải và giải nén [mã nguồn](https://github.com/DinhVietKhoi/viet-voice/archive/refs/heads/main.zip), hoặc clone repo.
2. Cài [Python và Python Launcher](https://www.python.org/downloads/).
3. Chạy `cai-dat-windows.bat`, sau đó `mo-cong-cu-windows.bat`.
4. Mở [http://127.0.0.1:8765](http://127.0.0.1:8765/).

Xem [hướng dẫn Windows và xử lý lỗi](WINDOWS.md). Bản CPU đã tạo và phát audio thật trên Windows 11/Python 3.12; chưa kiểm thử bộ cài bằng nhấp đúp trên mọi máy Windows.

### Linux / macOS

Các lệnh sau dùng Python 3.11 hoặc 3.12 đã cài sẵn:

```sh
git clone https://github.com/DinhVietKhoi/viet-voice.git
cd viet-voice
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn backend.app:app --host 127.0.0.1 --port 8765
```

Mở [http://127.0.0.1:8765](http://127.0.0.1:8765/). Linux/macOS chưa được kiểm thử với bản phát hành hiện tại. Trên macOS cũng có thể dùng `bash start.command` sau khi cài [uv](https://docs.astral.sh/uv/getting-started/installation/).

## Dùng hằng ngày

Nhập văn bản, chọn giọng rồi tạo bài đọc. Dùng dòng trống để tách đoạn. Giữ cửa sổ server mở trong lúc tạo; đóng tab trình duyệt không dừng tác vụ. Ctrl+C trong cửa sổ server để thoát.

Thư viện nằm trong `local-data/` và bị loại khỏi Git. Bài đang chạy khi server dừng được đánh dấu gián đoạn ở lần khởi động tiếp theo. Chỉ chạy **một server cho mỗi thư mục dữ liệu**.

Ứng dụng dành cho sử dụng local, **không có đăng nhập hoặc phân quyền**. Giữ địa chỉ `127.0.0.1`; không mở trực tiếp cổng này ra Internet. Xem [SECURITY.md](SECURITY.md).

## Training và lựa chọn khác

Giọng mặc định là **Hữu Đạt gốc của KorvaTTS**. Thử nghiệm LoRA riêng với VieNeu v3 Turbo đã chạy thật **3 bước** và lưu adapter; đó chỉ là kiểm tra kỹ thuật, không chứng minh giọng hay hơn và không được dùng làm giọng mặc định. Xem [pipeline và giới hạn](training/vieneu/README.md).

Chuẩn bị dữ liệu cần bản ghi, transcript, thông tin buổi thu và quyền sử dụng phù hợp. Không đưa audio cá nhân, bằng chứng đồng ý hoặc checkpoint vào Git. Pipeline training đầy đủ tới merge trên dataset thực chưa được kiểm chứng toàn bộ.

VoxCPM2 là lựa chọn thử nghiệm, cài riêng qua `requirements-voxcpm.txt`. Bản CPU mặc định không cài VoxCPM/PyTorch; chưa kiểm thử lựa chọn này trên Windows trong bản hiện tại. Mô tả cảm xúc/phong cách không bảo đảm kết quả chính xác.

## Kiểm thử và đóng góp

Đã kiểm tra tạo audio CPU, tiến độ, hủy, tải WAV/TXT, khôi phục thư viện và chạy từ môi trường Python sạch trên Windows. Cấu hình 8 luồng được chọn sau phép đo 2/4/8 luồng trên một máy; không phải tối ưu cho mọi CPU. [Số đo CPU](evaluation/long-form/cpu-benchmark.json) không phải điểm đánh giá độ tự nhiên.

Báo lỗi hoặc đề xuất tại [Issues](https://github.com/DinhVietKhoi/viet-voice/issues). Xem [CONTRIBUTING.md](CONTRIBUTING.md) và [hướng dẫn phát triển](TIEP-TUC-VOI-CODEX.md).

## Giấy phép

Mã riêng của dự án phát hành theo [MIT](LICENSE). Model, thư viện và asset bên thứ ba giữ giấy phép riêng; MIT của repo không thay thế các điều kiện đó. Xem [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Repo không kèm trọng số model, dataset cá nhân hoặc adapter thử nghiệm.
