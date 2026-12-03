# AI-Powered RBAC & Zero-Trust Policy Enforcement (Group Project)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/dungtangtri/AI-POW/blob/main/colab-poc/AI_RBAC_Colab_Demo.ipynb)

Dự án bài tập nhóm môn **An toàn thông tin** (Nhóm 3 thành viên), nghiên cứu và hiện thực hóa từ bài báo:  
> **Muppalaneni et al. (2025)** — *"AI-Powered Role-Based Access Control (RBAC): Automating Policy Enforcement in Enterprise Environments"*, *Journal of Advanced Computing Systems (JACS)*, Vol. 5(2), pp. 1–12.

Hệ thống mô phỏng doanh nghiệp **FinHealth Enterprise** (Y tế – **HIPAA**, Tài chính – **SOX / PCI-DSS**, Nhân sự – **GDPR**, Hạ tầng – **SOC 2**) theo kiến trúc **Zero Trust (NIST SP 800-207)**.

---

## Cấu trúc Hệ thống Theo Từng Thư mục Cấu phần

```text
AI-POW/
├── backend-spring/     # [Cấu phần 1] Java 21 + Spring Boot 3.4 PEP / IAM + Flyway + PostgreSQL 16
├── ai-rbac-service/    # [Cấu phần 2] Python FastAPI PDP + IsolationForest UEBA + Privilege Creep Engine
├── frontend-web/       # [Cấu phần 3] React 18 + Vite + TypeScript + Tailwind CSS Web Portal
├── colab-poc/          # [Cấu phần 4] Streamlit PoC Dashboard + Google Colab Notebook (chạy online)
├── slides/             # [Cấu phần 5] Bộ Slide Thuyết trình (.pptx) + Biểu đồ + Kịch bản nói
├── docs/               # [Cấu phần 6] Kế hoạch 3 thành viên, Đề cương báo cáo, Q&A & Ôn tập giữa kì
├── docker-compose.yml  # Điều phối PostgreSQL 16 + ai-rbac-service + backend-spring + frontend-web
├── .env.example
└── pyproject.toml
```

---

## 1. Chạy Hệ thống Website Microservice Thực tế (Spring Boot + PostgreSQL 16 + FastAPI + React)

* **`backend-spring/` (Port `8080`)**: Đóng vai trò **PEP (Policy Enforcement Point) + IAM + Resource API**. Chặn mọi API nghiệp vụ qua `@AiRbacProtected`, kiểm tra JWT `token_version` và bảo vệ endpoint thu hồi quyền `/api/internal/**` bằng chữ ký **HMAC-SHA256**.
* **`ai-rbac-service/` (Port `8000`)**: Đóng vai trò **PDP (Policy Decision Point)**. Nhận `POST /api/v1/evaluate` từ Spring Boot để chấm điểm rủi ro + XAI, và chủ động gọi ngược `POST /api/internal/permissions/revoke` (ký HMAC) sang Spring Boot để xóa quyền dư thừa trực tiếp trên PostgreSQL.
* **`frontend-web/` (Port `5173`)**: Giao diện Website gồm Đăng nhập Persona, Resource Portal + Modal Step-up MFA (`428`), SOC Governance Auto-Revoke và Audit Trail / Benchmark.

### Cách A: Chạy bằng Docker Compose (1 Lệnh)
```bash
docker compose up --build
# Truy cập Website: http://localhost:5173
```

### Cách B: Chạy Local với PostgreSQL 16 thật
1. Khởi động PostgreSQL 16 và tạo DB `ai_rbac` / `ai_rbac_test` (user `ai_rbac`, pass `ai_rbac_pass`).
2. Chạy AI-RBAC Service (`ai-rbac-service/`):
   ```bash
   .venv/bin/uvicorn app.main:app --app-dir ai-rbac-service --port 8000
   ```
3. Chạy Spring Boot Backend (`backend-spring/`):
   ```bash
   JAVA_HOME=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home mvn -f backend-spring/pom.xml spring-boot:run
   ```
4. Chạy React Frontend (`frontend-web/`):
   ```bash
   cd frontend-web && npm run dev
   ```

---

## 2. Chạy Online trên Google Colab (Cho cả 3 thành viên — Không cần cài đặt)

1. Nhấn vào nút **Open in Colab** ở đầu trang:  
   `https://colab.research.google.com/github/dungtangtri/AI-POW/blob/main/colab-poc/AI_RBAC_Colab_Demo.ipynb`
2. Chọn **Runtime → Run all** (`Ctrl+F9`) để tự động clone repo, chạy toàn bộ unit tests, mô phỏng 4 kịch bản, thu hồi Privilege Creep, vẽ biểu đồ Benchmark và tạo file Slide `.pptx`.
3. Đánh dấu `RUN_STREAMLIT_WEB = True` ở **Ô số 8** để mở Web Dashboard Streamlit 4 tab qua đường link `https://*.trycloudflare.com`.

### Chạy Dashboard Streamlit PoC Local
```bash
.venv/bin/streamlit run colab-poc/app.py
```

---

## 3. Chạy Kiểm thử Tự động Toàn Hệ thống

```bash
# Python Core Engine + FastAPI AI Service (12 tests)
.venv/bin/pytest -v

# Spring Boot + Real PostgreSQL 16 + Flyway (4 integration tests)
JAVA_HOME=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home mvn -f backend-spring/pom.xml test

# React TypeScript + Vite Build
cd frontend-web && npm run build

# Tái tạo lại Slide thuyết trình (.pptx)
.venv/bin/python slides/generate_slides.py
```
