# Phát triển Viet Voice

## Cấu trúc

- `backend/app.py`: FastAPI, API tạo giọng và chuẩn bị dataset.
- `backend/narration_jobs.py`: hàng đợi tạo bài đọc, trạng thái và thư viện local.
- `frontend/`: giao diện tạo giọng và trang Training Studio, JavaScript thuần.
- `config/narration.json`: cấu hình kể chuyện mặc định.
- `evaluation/long-form/`: văn bản, baseline được tạo từ model có sẵn và số đo CPU.
- `training/`: kiểm tra, chuẩn bị dữ liệu và pipeline VieNeu thử nghiệm riêng.

## Chạy để phát triển

Dùng Python 3.11 hoặc 3.12, tạo virtual environment rồi cài `requirements.txt`. Xem lệnh theo hệ điều hành trong [README](README.md). API tương tác ở `/api/docs`; trang chính ở `/`, trang kiểm tra training ở `/studio`.

Giữ server tại `127.0.0.1`; ứng dụng không có đăng nhập. Không chạy nhiều server cùng thư mục `local-data/`. Thay đổi backend có thể làm gián đoạn tác vụ đang tạo, vì vậy chờ xong hoặc hủy trước khi khởi động lại.

## Kiểm tra thay đổi

1. Chạy `python -m compileall backend training`, `python -m unittest discover -s tests -v` và `git diff --check`. CI kiểm tra Python 3.11/3.12 trên Windows và Ubuntu; kiểm tra CI không thay thế thử tạo audio thật.
2. Với thay đổi giao diện, kiểm tra màn hẹp/rộng, điều khiển bằng bàn phím và lỗi console.
3. Với thay đổi tạo giọng, tạo một câu ngắn thật; kiểm tra WAV phát được, tiến độ, hủy và lỗi đầu vào.
4. Với hàng đợi/thư viện, kiểm tra tải WAV/TXT, mở lại trang và khởi động lại server. Không ghi đè bài đọc của người dùng để thử.
5. Ghi rõ hệ điều hành, runtime, model và phần chưa kiểm thử trong PR.

Không dùng trạng thái tiến độ giả hoặc audio mẫu để chứng minh một lượt tạo/training đã chạy. Chỉ báo cải thiện chất lượng khi có so sánh nghe trên câu chưa dùng để train; loss hoặc ASR không thay cho đánh giá độ tự nhiên.

## Training

App mặc định dùng KorvaTTS; thử nghiệm VieNeu là pipeline khác. Đọc [training/vieneu/README.md](training/vieneu/README.md) trước khi sửa. Test 3 bước đã lưu adapter thật nhưng chưa chứng minh cải thiện và không được dùng làm bản phát hành.

Dùng môi trường CUDA riêng; không đưa dependency training vào bản CPU mặc định. Giữ train/validation độc lập theo buổi thu, kiểm quyền sử dụng và transcript, đo tài nguyên thực tế. Không commit dataset, bằng chứng đồng ý, đường dẫn cá nhân, token, checkpoint hoặc model cache.

Xem [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md) và [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
