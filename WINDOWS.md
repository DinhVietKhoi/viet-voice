# Chạy bản thử nghiệm trên Windows

Đây là bản đọc giọng **Korva trên CPU**, mặc định Hữu Đạt. Không cần GPU để tạo audio. Training là pipeline thử nghiệm riêng; không có checkpoint nâng chất lượng đã được duyệt.

1. Giải nén toàn bộ dự án vào một thư mục trên ổ đĩa có đủ chỗ trống. Không chạy trực tiếp từ bên trong file ZIP.
2. Cài [Python 3.11 hoặc 3.12 64-bit](https://www.python.org/downloads/) và **Python Launcher**. Bản tạo giọng không cài CUDA, driver hoặc PyTorch.
3. Nhấp đúp `cai-dat-windows.bat`, đợi tải và cài xong. Kiểm tra dòng `KorvaTTS / API: OK`. Lỗi cài đặt sẽ giữ cửa sổ để đọc. Môi trường Windows 11/Python 3.12 đã tạo và phát audio thật trong phiên 19/12/2026; chưa thử chạy bằng nhấp đúp trên mọi máy Windows.
4. Nhấp đúp `mo-cong-cu-windows.bat`, giữ cửa sổ đó mở và vào [http://127.0.0.1:8765](http://127.0.0.1:8765). Chọn bộ máy và tạo giọng, rồi nghe trực tiếp. Dừng bằng Ctrl+C trong cửa sổ chạy.

Lần đầu tạo giọng cần tải trọng số từ Hugging Face, không nằm sẵn trong gói. Từ những lần sau có thể dùng cache đã tải. Không chạy nhiều server cho cùng thư mục dữ liệu.

Nếu cổng 8765 trùng chương trình khác, mở PowerShell tại thư mục dự án:

```powershell
$env:VIET_VOICE_PORT = "8766"
.\mo-cong-cu-windows.bat
```

Hoặc chạy `.\.venv\Scripts\python.exe -m backend.launch`. Trình mở trang dùng đúng cổng đã chọn. Để dùng lại lâu dài, đặt biến môi trường người dùng `VIET_VOICE_PORT` trong Windows rồi mở cửa sổ chạy mới.

Hữu Đạt được chọn mặc định. Xuống dòng trống để nghỉ giữa đoạn, theo dõi số đoạn đã xong, nghe/tải kết quả trong thư viện. Có thể đóng trang và mở lại; giữ server chạy để bài đang tạo tiếp tục. Dừng server giữa bài sẽ ghi nhận bài bị gián đoạn ở lần mở kế tiếp.

Mục **Ngắt nghỉ và phát âm nâng cao · Korva** cho thêm khoảng lặng dấu câu bằng cách tách vế (mặc định tắt, có thể rời giọng), chèn `[pause=1.5s]` khi bật và khai báo từ điển theo dòng `Chữ gốc = Cách đọc`. Nội dung TXT vẫn giữ chữ gốc. Đọc theo lô, mỗi câu một WAV và có thời lượng: xem [README](README.md#đọc-từng-câu-cho-pipeline-phim).

VoxCPM không nằm trong bản CPU mặc định. Chỉ cài `requirements-voxcpm.txt` trong môi trường riêng khi muốn thử và đã kiểm tra tương thích GPU. Phần LoRA xem `training/vieneu/README.md`.

Phần `training/` là pipeline thử nghiệm riêng: VieNeu đã chạy test kỹ thuật 3 bước và lưu adapter, chưa chứng minh chất lượng tốt hơn và không thay thế Hữu Đạt mặc định. Kiểm tra giấy phép từng mô hình và quyền sử dụng dữ liệu trước khi huấn luyện hoặc chia sẻ.
