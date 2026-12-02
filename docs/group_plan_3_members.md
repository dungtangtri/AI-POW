# Kế hoạch Thực hiện Bài tập Nhóm (3 Thành viên — Sprint 5 Ngày)

**Đề tài**: *AI-Powered Role-Based Access Control (RBAC): Automating Policy Enforcement in Enterprise Environments*  
**Trọng tâm môn học**: An toàn thông tin & Quản trị truy cập (RBAC, IAM, Zero Trust, Compliance)  
**Sản phẩm đầu ra**: Báo cáo nghiên cứu (15–20 trang) + Slide thuyết trình (`slides/AI_RBAC_Presentation.pptx`) + Demo PoC (`app.py`).

---

## 1. Phân công Vai trò Chính thức (3 Thành viên)

| Thành viên | Vai trò | Nhiệm vụ chính | Sản phẩm bàn giao |
| :--- | :--- | :--- | :--- |
| **Thành viên 1 (TV1)** | **Security Architect & Report Lead** | Nghiên cứu sâu lý thuyết RBAC, IAM, Zero Trust (NIST SP 800-207), Compliance (HIPAA, GDPR, SOX, PCI-DSS); chuẩn hóa ma trận phân quyền & SoD; viết phần phản biện rủi ro ATTT; biên tập & chuẩn hóa tài liệu tham khảo của Báo cáo. | Chương 1, Chương 2, mục Phản biện Chương 4; File Báo cáo hoàn chỉnh (DOCX/PDF); Thuyết trình Slide 1–6. |
| **Thành viên 2 (TV2)** | **AI/ML & PoC Developer** | Vận hành & tùy biến mã nguồn Demo PoC (`src/`, `app.py`, `tests/`); giải thích cơ chế `IsolationForest` UEBA, Contextual Risk Score, Explainable AI và Privilege Creep Auto-Revoke; xuất biểu đồ/số liệu thực nghiệm; quay video demo backup 3 phút. | PoC chạy ổn định (`pytest` 8/8 pass); Chương 3 (Kiến trúc kỹ thuật); Video backup demo; Thuyết trình Slide 7–11 + Live Demo. |
| **Thành viên 3 (TV3)** | **Case Study, Evaluation & Slide Lead** | Phân tích 2 Case Study (Y tế – HIPAA & Tài chính – SOX/PCI-DSS); đối chiếu công cụ thị trường (Entra ID PIM, AWS IAM Access Analyzer, Okta, OPA); tổng hợp kết quả benchmark vào Chương 4; hoàn thiện Slide & bộ Q&A phản biện. | Chương 4 (Case Study & đối chiếu thực tế), Chương 5; Bộ Slide 16 trang (`.pptx`); Tài liệu Q&A; Thuyết trình Slide 12–16. |

---

## 2. Lộ trình Chi tiết 5 Ngày

### Ngày 1 — Khởi động, Thống nhất Khung & Chạy thử PoC (4–5 giờ)
- **Cả nhóm (30 phút)**: Đọc lướt bài báo gốc (`Muppalaneni et al., 2025`), thống nhất đề cương trong [report_outline.md](file:///Users/dungtangtri/Documents/AI-POW/docs/report_outline.md).
- **TV1**: Rà soát chuẩn NIST RBAC, NIST SP 800-207 Zero Trust và bảng ánh xạ HIPAA/GDPR/SOX/PCI-DSS.
- **TV2**: Cài đặt `.venv`, chạy `pytest` và `streamlit run app.py` để nắm chắc luồng hoạt động của cả 4 tab.
- **TV3**: Thu thập thông tin đối chiếu cho Entra ID PIM, AWS IAM Access Analyzer, Okta và OPA.
- **Checkpoint cuối Ngày 1**: PoC chạy thành công trên máy TV2; cả 3 thành viên chốt xong các mục được phân công.

### Ngày 2 — Viết Nội dung Lõi & Case Study (6–8 giờ)
- **TV1**: Viết nháp hoàn chỉnh Chương 1 và Chương 2 (khoảng 6–7 trang).
- **TV2**: Viết Chương 3 (mô tả kiến trúc PEP/PDP, công thức Risk Score, XAI, thuật toán Isolation Forest & Peer-Group Baseline) và chụp sẵn ảnh màn hình các tab Dashboard.
- **TV3**: Viết phần Case Study Y tế & Tài chính + bảng đối chiếu công cụ doanh nghiệp trong Chương 4.
- **Checkpoint cuối Ngày 2**: Hoàn thành ~70% bản nháp nội dung báo cáo.

### Ngày 3 — Thực nghiệm, Phản biện & Tinh chỉnh Slide (5–6 giờ)
- **TV2**: Chạy benchmark trên 300 truy vấn, kiểm tra lại số liệu trên `slides/generate_slides.py` và gửi ảnh biểu đồ cho TV1 đưa vào báo cáo.
- **TV1**: Viết mục Phản biện bài báo gốc & Thách thức triển khai thực tế (False Positive, XAI, Cold-Start, Adversarial ML, Privacy).
- **TV3**: Mở file `slides/AI_RBAC_Presentation.pptx` kiểm tra bố cục, font tiếng Việt, hiệu chỉnh lời dẫn từ `slides/slide_script_and_notes.md`.
- **Checkpoint cuối Ngày 3**: Đủ toàn bộ nội dung 5 chương + bộ slide hoàn chỉnh.

### Ngày 4 — Ghép Báo cáo, Định dạng & Quay Video Backup (4–5 giờ)
- **TV1 + TV3**: Ghép tất cả các chương vào bản Báo cáo chính thức, đánh số hình/bảng, kiểm tra trích dẫn chuẩn NIST/IEEE/ACM.
- **TV2**: Quay video màn hình kịch bản Live Demo 3 phút (lưu dự phòng trường hợp máy chiếu/laptop gặp trục trặc khi lên lớp).
- **Cả nhóm**: Đọc chéo báo cáo và slide để đảm bảo thuật ngữ nhất quán.

### Ngày 5 — Tổng duyệt (Dry-Run) & Luyện Q&A (3 giờ)
- **Dry-run lần 1 & 2**: Bấm giờ đúng 13 phút (TV1: 4p15, TV2: 5p30 gồm Live Demo 3p, TV3: 3p30).
- **Luyện Q&A**: Kiểm tra lẫn nhau dựa trên 10 câu hỏi trong [qa_preparation.md](file:///Users/dungtangtri/Documents/AI-POW/docs/qa_preparation.md).
- **Nộp bài**: Kiểm tra đủ gói nộp gồm Báo cáo (`.pdf`/`.docx`), Slide (`.pptx`), Video backup và Mã nguồn PoC (`README.md`).
