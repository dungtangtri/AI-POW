# AI-Powered RBAC & Zero-Trust Policy Enforcement (Group Project)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/dungtangtri/AI-POW/blob/main/colab-poc/AI_RBAC_Colab_Demo.ipynb)

Dự án bài tập nhóm học phần **IT6012 - Giải Pháp An Ninh Mạng Cho Doanh Nghiệp** (Nhóm 3 thành viên), hiện thực hóa lý thuyết và thực hành **Pha 1** (*Định nghĩa vai trò & chính sách tuân thủ*) và **Pha 2** (*Cưỡng chế chính sách thời gian thực bằng AI*) từ bài báo:  
> **Muppalaneni et al. (2025)** — *"AI-Powered Role-Based Access Control (RBAC): Automating Policy Enforcement in Enterprise Environments"*, *Journal of Advanced Computing Systems (JACS)*, Vol. 5(2), pp. 1–12.

Hệ thống mô phỏng doanh nghiệp **FinHealth Enterprise** dựa theo hai Case Study thực tế của bài báo (Y tế – **HIPAA**, Tài chính – **SOX / PCI-DSS**, Nhân sự – **GDPR**, Hạ tầng – **SOC 2**) trên kiến trúc **Zero Trust (NIST SP 800-207)**.

---

## Cấu trúc Hệ thống Theo Từng Thư mục Cấu phần

```text
AI-POW/
├── backend-spring/     # [Cấu phần 1] Java 21 + Spring Boot 3.4 PEP / IAM + Flyway + PostgreSQL 16
├── ai-rbac-service/    # [Cấu phần 2] Python FastAPI PDP + RandomForest (Pha 1) + IsolationForest UEBA (Pha 2)
├── frontend-web/       # [Cấu phần 3] React 18 + Vite + TypeScript + Tailwind CSS Web Portal
├── colab-poc/          # [Cấu phần 4] Streamlit PoC Dashboard + Google Colab Notebook (chạy online)
├── slide+ báo cáo/     # [Cấu phần 5] Báo cáo Word (IEEE & HUST), Slide (.pptx) và biểu đồ thực nghiệm
├── docs/               # [Cấu phần 6] Đề cương báo cáo, phân công 3 thành viên & Q&A
├── docker-compose.yml  # Điều phối PostgreSQL 16 + ai-rbac-service + backend-spring + frontend-web
├── .env.example
└── pyproject.toml
```

---

## 1. Chạy Hệ thống Website Microservice Thực tế (Spring Boot + PostgreSQL 16 + FastAPI + React)

* **`backend-spring/` (Port `8080`)**: Đóng vai trò **PEP (Policy Enforcement Point) + IAM + Resource API**. Chặn mọi API nghiệp vụ qua `@AiRbacProtected`, kiểm tra JWT `token_version` và bảo vệ endpoint đồng bộ quyền `/api/internal/**` bằng chữ ký **HMAC-SHA256**.
* **`ai-rbac-service/` (Port `8000`)**: Đóng vai trò **PDP (Policy Decision Point)**. Vận hành `RandomForestClassifier` (Pha 1 — `POST /api/v1/roles/recommend`) và `IsolationForest` UEBA + XAI (Pha 2 — `POST /api/v1/evaluate`), đồng thời gọi ngược `POST /api/internal/permissions/revoke` (ký HMAC) sang Spring Boot để đồng bộ quyền trên PostgreSQL (`POST /api/v1/roles/sync-permissions`).
* **`frontend-web/` (Port `5173`)**: Giao diện Website gồm Đăng nhập Persona, Resource Portal + Modal Step-up MFA (`428`), Role Definition & Dynamic Sync (`Pha 1 & 2`) và Audit Trail / Benchmark.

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
2. Chọn **Runtime → Run all** (`Ctrl+F9`) để chạy toàn bộ unit tests, mô phỏng 4 kịch bản, thực nghiệm gợi ý vai trò Random Forest (Pha 1), đồng bộ quyền động (Pha 2) và vẽ biểu đồ Benchmark.

### Chạy Dashboard Streamlit PoC Local
```bash
.venv/bin/streamlit run colab-poc/app.py
```

---

## 3. Chạy Kiểm thử Tự động Toàn Hệ thống

```bash
# Python Core Engine (Pha 1 Random Forest & Pha 2 Isolation Forest) + FastAPI AI Service (12 tests)
.venv/bin/pytest ai-rbac-service/tests -v

# Spring Boot + Real PostgreSQL 16 + Flyway (4 integration tests)
JAVA_HOME=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home mvn -f backend-spring/pom.xml test

# React TypeScript + Vite Build
cd frontend-web && npm run build

# Tái tạo Slide & Báo cáo (IEEE & HUST)
.venv/bin/python "slide+ báo cáo/generate_hust_midterm_slides.py"
.venv/bin/python "slide+ báo cáo/generate_ieee_report.py"
.venv/bin/python "slide+ báo cáo/generate_hust_midterm_report.py"
```
