# AI-Powered RBAC & Zero-Trust Policy Enforcement (Group Project PoC)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/dungtangtri/AI-POW/blob/main/AI_RBAC_Colab_Demo.ipynb)

Dự án bài tập nhóm môn **An toàn thông tin** (Nhóm 3 thành viên), nghiên cứu và hiện thực hóa mô phỏng từ bài báo:  
> **Muppalaneni et al. (2025)** — *"AI-Powered Role-Based Access Control (RBAC): Automating Policy Enforcement in Enterprise Environments"*, *Journal of Advanced Computing Systems (JACS)*, Vol. 5(2), pp. 1–12.

Hệ thống mô phỏng doanh nghiệp **FinHealth Enterprise** (kết hợp Y tế – **HIPAA** và Tài chính – **SOX / PCI-DSS**) để so sánh trực quan **Static RBAC truyền thống** và **AI-Powered Dynamic RBAC** tích hợp **Zero Trust (NIST SP 800-207)**.

---

## Chạy Online trên Google Colab (Cho cả 3 thành viên — Không cần cài đặt)

1. Nhấn vào nút **Open in Colab** ở đầu trang (hoặc mở trực tiếp link: `https://colab.research.google.com/github/dungtangtri/AI-POW/blob/main/AI_RBAC_Colab_Demo.ipynb`).
2. Chọn **Runtime → Run all** (`Ctrl+F9`): Notebook tự động `git clone` toàn bộ dự án, chạy 8/8 unit tests, mô phỏng 4 kịch bản, phát hiện & thu hồi Privilege Creep, vẽ biểu đồ Benchmark và tạo file Slide `.pptx`.
3. Chỉnh các thanh trượt ở **Ô số 4 (Interactive Request Tester)** để thử nghiệm các tham số truy cập tùy chỉnh ngay trên Colab.
4. Đánh dấu `RUN_STREAMLIT_WEB = True` ở **Ô số 8** để mở giao diện **Web Dashboard Streamlit 4 tab** online qua đường link `https://*.trycloudflare.com`.

---

## Cấu trúc Thư mục

```text
AI-POW/
├── AI_RBAC_Colab_Demo.ipynb        # Notebook Google Colab chạy toàn bộ dự án online
├── build_colab_notebook.py         # Script tái tạo file Colab notebook
├── app.py                          # Giao diện Dashboard Streamlit (4 tab tương tác)
├── requirements.txt                # Thư viện Python (tương thích Python 3.9+)
├── pyproject.toml                  # Cấu hình pytest
├── src/
│   ├── models.py                   # Data models, Role-Permission, Compliance & SoD rules
│   ├── data_generator.py           # Sinh 18 users, 1.800 logs (30 ngày), 300 benchmark & 4 presets
│   ├── ml_engine.py                # IsolationForest UEBA, Privilege Creep Analyzer, Benchmark
│   ├── policy_engine.py            # Static RBAC vs AI-Powered Zero-Trust RBAC + XAI reasons
│   └── audit_logger.py             # Automated Compliance Audit Trail (JSONL / DataFrame / CSV)
├── tests/
│   └── test_ai_rbac.py             # 8 automated unit tests (pytest)
├── slides/
│   ├── generate_slides.py          # Script sinh Slide PowerPoint + biểu đồ từ số liệu PoC thật
│   ├── AI_RBAC_Presentation.pptx   # Bộ Slide thuyết trình 16 trang (kèm Speaker Notes)
│   ├── slide_script_and_notes.md   # Kịch bản thuyết trình ~13 phút cho TV1, TV2, TV3
│   └── assets/                     # Biểu đồ matplotlib nhúng trong slide
└── docs/
    ├── group_plan_3_members.md     # Kế hoạch Sprint 5 ngày cho 3 thành viên
    ├── report_outline.md           # Đề cương Báo cáo 5 chương + Tài liệu tham khảo chuẩn NIST
    ├── qa_preparation.md           # 10 câu hỏi phản biện trọng tâm & gợi ý trả lời
    └── midterm_study_guide.md      # Tài liệu ôn tập & chuẩn bị báo cáo giữa kì
```

---

## Hướng dẫn Cài đặt & Chạy Local (1 Lệnh)

### 1. Cài đặt môi trường (nếu chưa có `.venv`)
```bash
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
```

### 2. Chạy Dashboard Demo PoC
```bash
.venv/bin/streamlit run app.py
```

### 3. Chạy Kiểm thử Tự động (`pytest`)
```bash
.venv/bin/pytest -v tests/test_ai_rbac.py
```

### 4. Tái tạo lại Bộ Slide Thuyết trình (`.pptx`)
```bash
PYTHONPATH=. .venv/bin/python slides/generate_slides.py
```

---

## Kịch bản Live Demo Nhanh (3 Phút)

1. **Tab 1 — Live Access Simulator**:
   - Bấm **Kịch bản A (`Intern` export `client_transactions`)**: Cả Static RBAC và AI-RBAC đều chặn (`DENY_AND_ALERT`).
   - Bấm **Kịch bản B (`Financial_Analyst` lúc 03:00 sáng, thiết bị lạ, IP Nga, export 800 bản ghi)**: **Static RBAC cho qua (`ALLOW`)**, trong khi **AI-RBAC chặn (`DENY_AND_ALERT`)** với Risk Score > 0.90 và các dòng giải thích **Explainable AI (XAI)**.
   - Bấm **Kịch bản C (`Doctor` trực tối 21:30 qua Wi-Fi ngoài, chưa MFA)**: **AI-RBAC yêu cầu `STEP_UP_MFA`** (không khóa cứng gây gián đoạn cấp cứu).
2. **Tab 2 — Privilege Creep & Role Mining**:
   - Quan sát 3 tài khoản tích tụ quyền dư thừa từ bộ phận cũ (`u_hr_01`, `u_nurse_02`, `u_intern_01`) → bấm **"Auto-Revoke tất cả quyền dư thừa"** để đưa tuân thủ Least Privilege về **100%**.
3. **Tab 3 — Compliance & Audit Trails**:
   - Lọc nhật ký kiểm toán theo chuẩn `HIPAA`, `SOX`, `PCI_DSS` và xuất CSV.
4. **Tab 4 — Benchmark Evaluation**:
   - Xem biểu đồ định lượng trên 300 truy vấn: Static RBAC bỏ sót `0/60` (0%) Insider Threat, trong khi AI-RBAC phát hiện `60/60` (100%).
