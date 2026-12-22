# Thành phần ngoài / Third-party notices

Mã riêng của Viet Voice phát hành theo [MIT](LICENSE). Giấy phép này không cấp lại quyền đối với model, thư viện, bản ghi hay asset của bên thứ ba. Kiểm tra điều kiện của phiên bản cụ thể trước khi đóng gói hoặc phân phối lại.

- **KorvaTTS**: [upstream](https://github.com/dogenthq/KorvaTTS), code/model được nhà phát hành công bố Apache-2.0. Bản CPU dùng `korvatts==0.1.3`. Các mẫu `evaluation/long-form/*.wav` do dự án tạo từ model có sẵn, không phải model dự án đã train. Xem [bản giấy phép kèm mẫu](evaluation/long-form/KORVA-LICENSE.txt). Giữ license/NOTICE upstream khi phân phối thành phần áp dụng. Repo không kèm weights.
- **pyworld / WORLD**: [upstream](https://github.com/JeremyCCHsu/Python-Wrapper-for-World-Vocoder), dùng để chỉnh cao độ trong các kiểu đọc. Giữ giấy phép upstream khi phân phối.
- **YODAS2**: [dataset](https://huggingface.co/datasets/espnet/yodas2), được nhà phát hành công bố CC BY 3.0. `training/build_dataset.py` tải về máy để thử nghiệm học cách kể; repo không kèm bản ghi, lời chép hay checkpoint từ nguồn này.
- **VieNeu v3 Turbo**: [code](https://github.com/pnnbao97/VieNeu-TTS), [model](https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo). Chỉ dùng trong pipeline training thử nghiệm riêng, không tạo giọng Hữu Đạt của app. Revision, xác nhận quyền của nhà phát hành và giới hạn thử nghiệm ở [training/vieneu/README.md](training/vieneu/README.md); giấy phép code upstream ở [LICENSE.upstream.txt](training/vieneu/LICENSE.upstream.txt). Không kèm adapter hoặc weights.
- **VoxCPM**: [upstream](https://github.com/OpenBMB/VoxCPM), lựa chọn tùy chọn ngoài bản CPU mặc định. Kiểm tra giấy phép code, weights và asset theo revision trước khi sử dụng/phân phối.
- **Các tư liệu đánh giá FPT/Korva lịch sử**: nguồn và giới hạn ở [evaluation/so-sanh/README.md](evaluation/so-sanh/README.md), kèm `FPT-LICENSE.txt`. Việc có nguồn hoặc license dataset không tự chứng minh người đọc đã đồng ý cho mọi kiểu sử dụng giọng.

Các dependency Python giữ giấy phép riêng; danh sách dependency nằm trong `requirements.txt` và `requirements-voxcpm.txt`. Không đóng gói dữ liệu cá nhân, bằng chứng đồng ý, token hoặc checkpoint vào bản chia sẻ.
