# Đề cương Báo cáo Lý thuyết & Thực hành AI-Powered RBAC (Pha 1 & Pha 2)

**Tên đề tài**: *Hiện thực hóa Lý thuyết và Thực hành Mô hình AI-Powered RBAC trong Kiến trúc Zero Trust Doanh nghiệp*  
**Bài báo gốc**: Rajendra Muppalaneni, Anil Chowdary Inaganti, Nischal Ravichandran, Sai Rama Krishna Nersu (2025). *"AI-Powered Role-Based Access Control (RBAC): Automating Policy Enforcement in Enterprise Environments"*. Journal of Advanced Computing Systems (JACS), Vol. 5(2), pp. 1–12. DOI: `10.69987/JACS.2025.50201`.

---

## Cấu trúc Chi tiết (Bám sát Lý thuyết & Thực hành Pha 1 & Pha 2)

### Chương 1 / Mục I–II: Cơ sở Lý thuyết AI-Powered RBAC theo Bài báo
- **Bối cảnh chuyển dịch Cloud & IAM doanh nghiệp**: Quy mô người dùng, hệ thống phân tán và yêu cầu tuân thủ **HIPAA, GDPR, SOX, PCI-DSS, SOC 2**.
- **Pha 1 — Định nghĩa vai trò và chính sách (Defining Roles and Access Control Policies)**: Phân tích hành vi truy cập lịch sử và cơ cấu phòng ban để tự động gợi ý vai trò, ánh xạ chính sách tuân thủ.
- **Pha 2 — Cưỡng chế chính sách thời gian thực (AI-Driven Policy Enforcement)**: Giám sát liên tục hoạt động người dùng, phản ứng tự động (MFA / chặn / đồng bộ quyền động) và tạo nhật ký kiểm toán tự động (*Automated Audit Trails*).

### Chương 2 / Mục III: Mô hình Học máy & Kiến trúc Zero Trust (NIST SP 800-207)
- **Kiến trúc Microservice PEP ↔ PDP**: `backend-spring` (PEP + IAM), `ai-rbac-service` (PDP), `frontend-web` (React Portal) và PostgreSQL 16 (Flyway V1/V2, 7 bảng).
- **Pha 1 — `RandomForestClassifier`**: 100 cây quyết định trên 10 đặc trưng hành vi tài nguyên × hành động (5-fold CV `98.2%`).
- **Pha 2 — `IsolationForest` UEBA + XAI**: 150 cây iTree trên 9 đặc trưng ngữ cảnh, chuẩn hóa `P10–P99`, công thức `Risk = min(1.0, 0.35 * ML_Score + 0.70 * Contextual_Risk)` và ba ngưỡng `ALLOW` / `STEP_UP_MFA (428)` / `DENY_AND_ALERT (403)`.
- **Bảo mật Microservice**: Ký `HMAC-SHA256` chống Replay/Timing Attack và tăng `token_version` vô hiệu hóa JWT cũ tức thời.

### Chương 3 / Mục IV–V: Triển khai Thực hành & Kết quả Thực nghiệm theo 2 Case Study
- **Case Study 1 (Y tế — HIPAA)** & **Case Study 2 (Tài chính — SOX/PCI-DSS)** trên dữ liệu mô phỏng **FinHealth Enterprise** (18 nhân sự, 6 vai trò, 1.800 logs 30 ngày).
- **Đặc tả API Microservice** (`/api/v1/roles/recommend`, `/api/v1/roles/sync-permissions`, `/api/v1/evaluate`, `/api/auth/mfa/verify`, `/api/internal/permissions/revoke`) và bảng mã lỗi HTTP.
- **Kết quả Thực nghiệm**: `Random Forest` đạt CV Accuracy `98.2%`, đồng bộ `100.0%` Role Alignment; Benchmark 300 truy vấn nâng `Insider Recall` từ `0.0%` lên `100.0%`, `F1-Score` từ `57.1%` lên `100.0%` (`FPR = 0.0%`); 12 Pytest + 4 Spring Boot PG16 tests + Vite build đạt 100%.

### Chương 4 / Mục VI: Phân công Nhóm 3 Học viên & Kết luận
- **Tăng Trí Dũng (`20261277M`)**: `backend-spring/` PEP, JWT `token_version`, HMAC-SHA256, PostgreSQL 16 & Integration Tests.
- **Nguyễn Khánh Linh (`20261272M`)**: `ai-rbac-service/` Random Forest (Pha 1), Isolation Forest UEBA & XAI (Pha 2), Benchmark & Pytest.
- **Trần Minh Quang (`20261269M`)**: `frontend-web/`, `colab-poc/`, ánh xạ 2 Case Study bài báo, Báo cáo (IEEE & HUST) & Slide.
