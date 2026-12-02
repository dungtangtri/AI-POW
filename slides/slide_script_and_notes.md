# Kịch bản Thuyết trình & Speaker Notes (Tổng thời lượng: ~13 phút)

> **Phân công trình bày**:
> - **TV1 (Slide 1–6)**: ~4 phút 15 giây — Đặt vấn đề, Phương pháp 3 pha AI-RBAC, Zero Trust & Compliance.
> - **TV2 (Slide 7–11, gồm Live Demo 3 phút)**: ~5 phút 30 giây — Kiến trúc PoC, Risk Scoring/XAI, Privilege Creep, **Live Demo Streamlit** & Benchmark.
> - **TV3 (Slide 12–16)**: ~3 phút 30 giây — 2 Case Study, Công cụ thực tế, Phản biện bài báo gốc, Thách thức triển khai & Kết luận.

---

## Phần 1 — TV1: Nền tảng An toàn thông tin & Kiến trúc (Slide 1–6)

* **Slide 1 (0:45) — Giới thiệu**: Chào hỏi, giới thiệu tên đề tài (*AI-Powered RBAC: Automating Policy Enforcement in Enterprise Environments*), bối cảnh môn học và 3 thành viên.
* **Slide 2 (0:30) — Lộ trình**: Nêu nhanh 3 phần trình bày của TV1, TV2, TV3.
* **Slide 3 (1:00) — Đặt vấn đề**: Nhấn mạnh 2 lỗ hổng chí mạng của RBAC truyền thống trong hạ tầng Cloud: (1) quản trị thủ công dễ sai cấu hình; (2) **Privilege Creep** (tích tụ quyền cũ khi chuyển phòng ban) và sự bất lực của Static RBAC trước tài khoản bị chiếm đoạt (đúng role nhưng truy cập lúc 03:00 sáng).
* **Slide 4 (0:45) — So sánh Static vs AI-RBAC**: Chỉ ra 6 điểm nâng cấp từ phân quyền tĩnh sang kiểm soát thích ứng theo ngữ cảnh.
* **Slide 5 (1:00) — Khung 3 Pha**: Trình bày vòng đời *Pha 1 (Role Definition & Compliance) → Pha 2 (AI-Driven Policy Enforcement) → Pha 3 (ML Continuous Improvement)*.
* **Slide 6 (0:50) — Zero Trust & Compliance**: Kết nối trực tiếp với **NIST SP 800-207 (PEP/PDP)** và 5 chuẩn tuân thủ (**HIPAA, GDPR, SOX, PCI-DSS, SOC 2**), chuyển micro cho TV2.

---

## Phần 2 — TV2: Demo PoC & Thực nghiệm Định lượng (Slide 7–11)

* **Slide 7 (0:55) — Kiến trúc PoC FinHealth Enterprise**: Giới thiệu mô hình doanh nghiệp giả lập kết hợp Y tế + Tài chính (18 users, 6 roles, 1.800 logs trong 30 ngày) và luồng xử lý 4 bước.
* **Slide 8 (0:55) — Risk Scoring & XAI**: Giải thích mô hình `IsolationForest` (9 đặc trưng) kết hợp 5 yếu tố ngữ cảnh Zero Trust, công thức `0.35 * ML + 0.70 * Context` và 3 ngưỡng quyết định (`ALLOW < 0.40`, `STEP-UP MFA [0.40, 0.70)`, `AUTO-BLOCK >= 0.70`) kèm lý do XAI.
* **Slide 9 (0:45) — Privilege Creep**: Chỉ vào biểu đồ `privilege_creep_chart.png` cho thấy 3 tài khoản (`u_hr_01`, `u_nurse_02`, `u_intern_01`) giữ quyền từ bộ phận cũ dù không dùng suốt 30 ngày.
* **Slide 10 (3:00) — LIVE DEMO trên Streamlit** (`streamlit run app.py`):
  1. **Tab 1 — Kịch bản A (`Intern` export `client_transactions`)**: Nhấn preset → chỉ ra cả Static RBAC & AI-RBAC cùng báo đỏ `DENY_AND_ALERT`.
  2. **Tab 1 — Kịch bản B (`Financial_Analyst` 03:00 sáng, thiết bị lạ, IP Nga, export 800 bản ghi)**: Nhấn preset → nhấn mạnh **Static RBAC báo `ALLOW` (bỏ sót!)**, còn **AI-RBAC báo `DENY_AND_ALERT`** với Risk Score > 0.90 và từng dòng XAI.
  3. **Tab 1 — Kịch bản C (`Doctor` trực tối 21:30 Wi-Fi ngoài, chưa MFA)**: Nhấn preset → **AI-RBAC báo `STEP_UP_MFA`** (không khóa cứng gây gián đoạn cấp cứu).
  4. **Tab 2 — Privilege Creep**: Chỉ ra 3 tài khoản dư thừa quyền → bấm **"Auto-Revoke tất cả quyền dư thừa"** → chỉ số tuân thủ Least Privilege nhảy lên **100%**.
  5. **Tab 3 — Compliance Audit Trails**: Lọc theo `SOX` hoặc `HIPAA` để cho thấy hệ thống tự động lưu vết cả hành động truy cập và hành động thu hồi quyền.
* **Slide 11 (0:50) — Kết quả Benchmark**: Chỉ vào `benchmark_chart.png` (300 requests): Static RBAC đạt 0% Insider Detection (`F1 = 57.1%`), AI-RBAC đạt **100% Insider Detection** (`F1 = 100%`, `FPR = 0%` trên tập kiểm thử sạch), đồng thời lưu ý trung thực về tỷ lệ FPR 2–5% trong thực tế nhiều nhiễu và cách giảm thiểu bằng Step-up MFA. Chuyển micro cho TV3.

---

## Phần 3 — TV3: Thực tiễn, Phản biện & Kết luận (Slide 12–16)

* **Slide 12 (0:50) — Case Study 1 (Y tế – HIPAA)**: Phân tích cách AI-RBAC bảo vệ hồ sơ bệnh án PHI và phát hiện hành vi xem trộm hồ sơ trái ca trực.
* **Slide 13 (0:55) — Case Study 2 (Tài chính – SOX/PCI-DSS) & Công cụ thực tế**: Liên hệ phân tách nhiệm vụ SoD trong ngân hàng và đối chiếu 4 công cụ thực tế (*Microsoft Entra ID PIM, AWS IAM Access Analyzer, Okta ITP, Open Policy Agent*).
* **Slide 14 (0:55) — Phản biện Bài báo gốc**: Nêu rõ 3 khoảng trống của bài báo Muppalaneni et al. (2025) (thiếu thuật toán cụ thể, không có thực nghiệm, một số trích dẫn yếu như ref [7], [14–15]) và cách nhóm đã khắc phục.
* **Slide 15 (0:55) — Thách thức Triển khai Thực tế**: Trình bày 5 rủi ro (*False Positive, Black-box XAI, Cold-Start, Adversarial ML/Data Poisoning, Employee Privacy*) và giải pháp phòng ngừa.
* **Slide 16 (0:30) — Kết luận & Q&A**: Tổng kết thông điệp cốt lõi (*AI nâng cấp RBAC từ tĩnh sang động theo Zero Trust*) và mời giảng viên/các bạn đặt câu hỏi.
