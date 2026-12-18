# Chạy bản thử nghiệm trên Windows

Đây là hướng dẫn chuẩn bị **ứng dụng đọc thử**, chưa phải quy trình huấn luyện. Script chưa được chạy kiểm chứng trên Windows hoặc RTX 3060 Ti; cài thành công không bảo đảm mô hình chạy vừa 8 GB VRAM hoặc tạo giọng tự nhiên. Cần Internet, đủ dung lượng cho thư viện và trọng số; lần đầu mô hình có thể mất nhiều phút tải.

1. Giải nén toàn bộ dự án vào một thư mục trên ổ đĩa có đủ chỗ trống. Không chạy trực tiếp từ bên trong file ZIP.
2. Cài driver NVIDIA phù hợp cho RTX 3060 Ti và [Python 3.11 64-bit](https://www.python.org/downloads/). Chọn cài cả **Python Launcher**. Script cài bản PyTorch CUDA 12.8; nếu driver quá cũ, PyTorch có thể không nhận GPU. Không cần tự cài CUDA Toolkit chỉ để dùng bản PyTorch này.
3. Nhấp đúp `cai-dat-windows.bat`, đợi tải và cài xong. Cuối quá trình, kiểm tra dòng `CUDA available: True` và tên GPU. `False` nghĩa là chưa nhận CUDA; xem lại driver và khởi động lại máy nếu cần. Script không tự thay đổi driver.
4. Nhấp đúp `mo-cong-cu-windows.bat`, giữ cửa sổ đó mở và vào [http://127.0.0.1:8765](http://127.0.0.1:8765). Chọn bộ máy và tạo giọng, rồi nghe trực tiếp. Dừng bằng Ctrl+C trong cửa sổ chạy.

Lần đầu tạo giọng cần tải trọng số từ nguồn của mô hình, không nằm sẵn trong gói. Korva chạy CPU; VoxCPM2 thử dùng GPU tùy môi trường và có thể hết VRAM, rất chậm hoặc gặp lỗi tương thích. Nếu có lỗi, giữ lại thông báo trên màn hình để điều tra. Nếu cổng 8765 đã được chương trình khác dùng, đóng chương trình đó trước khi chạy lại.

Phần `training/` là tài liệu thử nghiệm riêng; chưa có lượt huấn luyện được kiểm chứng trên máy này. Kiểm tra giấy phép từng mô hình và quyền sử dụng dữ liệu trước khi huấn luyện hoặc chia sẻ.
